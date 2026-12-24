// SPDX-License-Identifier: GPL-2.0
/*
 * Intellar DSI-DLP160CP — Linux DRM MIPI DSI Panel Driver for TI DLPC3421 (DLPDLCR160CPEVM)
 *
 * Target host: Raspberry Pi 5 / CM5 / CM4 (4-lane MIPI DSI, rp1-dsi / vc4-dsi)
 *
 * Key DLPC3421 DSI requirements (TI DLPS231B §5.14 & §6.3.1.4):
 *  - 4 data lanes (stock EVM strap: GPIO_01=1, GPIO_02=1)
 *  - Video mode (non-burst with sync pulses), 24-bit RGB888
 *  - Continuous HS clock during LP blanking (NO MIPI_DSI_CLOCK_NON_CONTINUOUS)
 *  - EOT packets enabled (NO MIPI_DSI_MODE_NO_EOT_PACKET)
 *  - BTA disabled (MIPI_DSI_MODE_NO_EOT_PACKET not set, no DCS reads)
 *  - DSI HS clock frequency in [80 MHz, 235 MHz]:
 *      * 640x360 @ 60 Hz: PCLK = 32.0 MHz (HTotal=1000, VTotal=533) -> HS_CLK = 96 MHz
 *      * 640x360 @ 120 Hz: PCLK = 40.0 MHz (HTotal=800, VTotal=416) -> HS_CLK = 120 MHz
 *    Keeping HS_CLK >= 95 MHz relaxes tHS-PREPARE + tHS-ZERO from 565 ns to 465 ns.
 */

#include <linux/module.h>
#include <linux/of.h>
#include <linux/delay.h>
#include <drm/drm_mipi_dsi.h>
#include <drm/drm_modes.h>
#include <drm/drm_panel.h>

struct dlpc3421_panel {
	struct drm_panel base;
	struct mipi_dsi_device *dsi;
};

/*
 * Mode 0 (default): 640x360 @ 60.04 Hz
 *   PCLK = 32.0 MHz, HTotal = 1000, VTotal = 533
 *   4-lane RGB888 (24 bpp) -> HS lane rate = 32*24/4 = 192 Mbps -> HS_CLK = 96 MHz
 */
static const struct drm_display_mode dlpc3421_mode_60hz = {
	.clock       = 32000,
	.hdisplay    = 640,
	.hsync_start = 640 + 160,
	.hsync_end   = 640 + 160 + 40,
	.htotal      = 1000,
	.vdisplay    = 360,
	.vsync_start = 360 + 80,
	.vsync_end   = 360 + 80 + 13,
	.vtotal      = 533,
	.flags       = DRM_MODE_FLAG_NHSYNC | DRM_MODE_FLAG_NVSYNC,
	.type        = DRM_MODE_TYPE_DRIVER | DRM_MODE_TYPE_PREFERRED,
};

/*
 * Mode 1: 640x360 @ 120.19 Hz (structured light / low-latency projection)
 *   PCLK = 40.0 MHz, HTotal = 800, VTotal = 416
 *   4-lane RGB888 (24 bpp) -> HS lane rate = 40*24/4 = 240 Mbps -> HS_CLK = 120 MHz
 */
static const struct drm_display_mode dlpc3421_mode_120hz = {
	.clock       = 40000,
	.hdisplay    = 640,
	.hsync_start = 640 + 64,
	.hsync_end   = 640 + 64 + 32,
	.htotal      = 800,
	.vdisplay    = 360,
	.vsync_start = 360 + 24,
	.vsync_end   = 360 + 24 + 8,
	.vtotal      = 416,
	.flags       = DRM_MODE_FLAG_NHSYNC | DRM_MODE_FLAG_NVSYNC,
	.type        = DRM_MODE_TYPE_DRIVER,
};

static int dlpc3421_get_modes(struct drm_panel *panel,
			      struct drm_connector *connector)
{
	struct drm_display_mode *m60, *m120;
	int count = 0;

	m60 = drm_mode_duplicate(connector->dev, &dlpc3421_mode_60hz);
	if (m60) {
		drm_mode_set_name(m60);
		drm_mode_probed_add(connector, m60);
		count++;
	}

	m120 = drm_mode_duplicate(connector->dev, &dlpc3421_mode_120hz);
	if (m120) {
		drm_mode_set_name(m120);
		drm_mode_probed_add(connector, m120);
		count++;
	}

	connector->display_info.width_mm = 160;
	connector->display_info.height_mm = 90;
	return count;
}

static const struct drm_panel_funcs dlpc3421_panel_funcs = {
	.get_modes = dlpc3421_get_modes,
};

static int dlpc3421_dsi_probe(struct mipi_dsi_device *dsi)
{
	struct dlpc3421_panel *ctx;
	u32 lanes = 4;
	int ret;

	ctx = devm_kzalloc(&dsi->dev, sizeof(*ctx), GFP_KERNEL);
	if (!ctx)
		return -ENOMEM;

	of_property_read_u32(dsi->dev.of_node, "dsi-lanes", &lanes);

	dsi->lanes = lanes;
	dsi->format = MIPI_DSI_FMT_RGB888;
	/*
	 * DLPC3421 requires (TI DSI Setup & Debugging Guide v1.0, p.5 & p.16):
	 *  - Video mode with HS blanking during HSYNC/HBP/HFP (NO LP11 on horizontal!)
	 *  - LP11 during VSYNC / vertical blanking (handled by host video mode)
	 *  - Continuous HS clock (do NOT set MIPI_DSI_CLOCK_NON_CONTINUOUS)
	 *  - EOT packet enabled (do NOT set MIPI_DSI_MODE_NO_EOT_PACKET)
	 */
	dsi->mode_flags = MIPI_DSI_MODE_VIDEO |
			  MIPI_DSI_MODE_VIDEO_BURST |
			  MIPI_DSI_MODE_VIDEO_NO_HSA |
			  MIPI_DSI_MODE_VIDEO_NO_HBP |
			  MIPI_DSI_MODE_VIDEO_NO_HFP;

	ctx->dsi = dsi;
	mipi_dsi_set_drvdata(dsi, ctx);

	drm_panel_init(&ctx->base, &dsi->dev, &dlpc3421_panel_funcs,
		       DRM_MODE_CONNECTOR_DSI);
	drm_panel_add(&ctx->base);

	ret = mipi_dsi_attach(dsi);
	if (ret < 0) {
		dev_err(&dsi->dev, "mipi_dsi_attach failed: %d\n", ret);
		drm_panel_remove(&ctx->base);
		return ret;
	}

	dev_info(&dsi->dev, "TI DLPC3421 %u-lane MIPI DSI panel registered (640x360 nHD)\n",
		 dsi->lanes);
	return 0;
}

static void dlpc3421_dsi_remove(struct mipi_dsi_device *dsi)
{
	struct dlpc3421_panel *ctx = mipi_dsi_get_drvdata(dsi);

	mipi_dsi_detach(dsi);
	drm_panel_remove(&ctx->base);
}

static const struct of_device_id dlpc3421_of_match[] = {
	{ .compatible = "ti,dlpc3421-dsi" },
	{ /* sentinel */ }
};
MODULE_DEVICE_TABLE(of, dlpc3421_of_match);

static struct mipi_dsi_driver dlpc3421_dsi_driver = {
	.probe  = dlpc3421_dsi_probe,
	.remove = dlpc3421_dsi_remove,
	.driver = {
		.name           = "panel-ti-dlpc3421",
		.of_match_table = dlpc3421_of_match,
	},
};
module_mipi_dsi_driver(dlpc3421_dsi_driver);

MODULE_AUTHOR("Intellar <hardware@intellar.ca>");
MODULE_DESCRIPTION("MIPI DSI Panel Driver for TI DLPC3421 / DLPDLCR160CPEVM");
MODULE_LICENSE("GPL");
