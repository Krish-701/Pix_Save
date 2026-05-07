from .pix_save_nodes import PixSaveAuto, PixSaveImage, PixSaveVideo, PixSaveLatent, PixSaveMask

NODE_CLASS_MAPPINGS = {
    "Pix Save Auto": PixSaveAuto,
    "Pix Save Image": PixSaveImage,
    "Pix Save Video": PixSaveVideo,
    "Pix Save Latent": PixSaveLatent,
    "Pix Save Mask": PixSaveMask,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Pix Save Auto": "📷 Pix Save Auto (Universal)",
    "Pix Save Image": "📷 Pix Save Image",
    "Pix Save Video": "🎥 Pix Save Video",
    "Pix Save Latent": "🔗 Pix Save Latent",
    "Pix Save Mask": "🖼️ Pix Save Mask",
}

WEB_DIRECTORY = "./js"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
