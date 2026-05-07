import torch
import numpy as np
from PIL import Image
import base64
from io import BytesIO
from datetime import datetime
from server import PromptServer
import json


def tensor_to_base64_image(tensor, format="PNG", quality=95):
    """Convert image tensor to base64 string."""
    img_numpy = 255. * tensor.cpu().numpy()
    img = Image.fromarray(np.clip(img_numpy, 0, 255).astype(np.uint8))
    buffered = BytesIO()
    if format == "PNG":
        img.save(buffered, format="PNG")
    else:
        img.save(buffered, format="JPEG", quality=quality)
    return base64.b64encode(buffered.getvalue()).decode()


def tensor_to_base64_video(frames, fps, format="mp4"):
    """Convert video frames tensor to base64 string."""
    import cv2
    import tempfile
    import os

    height, width = frames[0].shape[:2]
    
    with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as tmp:
        tmp_path = tmp.name
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(tmp_path, fourcc, fps, (width, height))
    
    for frame in frames:
        frame_uint8 = np.clip(frame * 255, 0, 255).astype(np.uint8)
        frame_bgr = cv2.cvtColor(frame_uint8, cv2.COLOR_RGB2BGR)
        out.write(frame_bgr)
    out.release()
    
    with open(tmp_path, 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    os.remove(tmp_path)
    return data


def send_save_event(event_type, data, custom_path=None):
    """Send save event to frontend."""
    payload = {
        "data": data,
        "custom_path": custom_path,
        "auto_download": custom_path is None or custom_path.strip() == ""
    }
    PromptServer.instance.send_sync(event_type, payload)


# =============================================================================
# NODE 1: Pix Save Auto - Automatically saves ANY output that passes through
# =============================================================================
class PixSaveAuto:
    """Universal passthrough node that auto-downloads any output to local machine."""
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
            },
            "optional": {
                "images": ("IMAGE",),
                "latent": ("LATENT",),
                "mask": ("MASK",),
                "audio": ("AUDIO",),
                "custom_path": ("STRING", {"default": ""}),
                "filename_prefix": ("STRING", {"default": "pix_auto"}),
            }
        }
    
    RETURN_TYPES = ("IMAGE","LATENT","MASK",)
    RETURN_NAMES = ("images","latent","mask",)
    FUNCTION = "process"
    CATEGORY = "Pix_Save"
    OUTPUT_NODE = True

    def process(self, images=None, latent=None, mask=None, audio=None, custom_path="", filename_prefix="pix_auto"):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Handle IMAGE type
            if images is not None:
                image_data_list = []
                for i in range(len(images)):
                    img_b64 = tensor_to_base64_image(images[i])
                    filename = f"{filename_prefix}_{timestamp}_{i+1:03d}.png"
                    image_data_list.append({
                        "filename": filename,
                        "data": img_b64,
                        "format": "png"
                    })
                
                send_save_event("pix_save_auto_images", {
                    "images": image_data_list,
                    "type": "image"
                }, custom_path)
                return (images,)
                
            # Handle LATENT
            elif latent is not None:
                samples = latent["samples"]
                image_data_list = []
                for i in range(len(samples)):
                    sample = samples[i]
                    sample = (sample - sample.min()) / (sample.max() - sample.min() + 1e-8)
                    sample = sample.mean(dim=0)
                    sample = sample.unsqueeze(-1).repeat(1, 1, 3)
                    
                    img_numpy = 255. * sample.cpu().numpy()
                    img = Image.fromarray(np.clip(img_numpy, 0, 255).astype(np.uint8))
                    buffered = BytesIO()
                    img.save(buffered, format="PNG")
                    img_b64 = base64.b64encode(buffered.getvalue()).decode()
                    
                    filename = f"{filename_prefix}_latent_{timestamp}_{i+1:03d}.png"
                    image_data_list.append({
                        "filename": filename,
                        "data": img_b64,
                        "format": "png"
                    })
                send_save_event("pix_save_auto_images", {
                    "images": image_data_list,
                    "type": "latent"
                }, custom_path)
                return (latent,)
                
            # Handle MASK
            elif mask is not None:
                mask_data = mask
                if len(mask_data.shape) == 2:
                    mask_data = mask_data.unsqueeze(0)
                
                image_data_list = []
                for i in range(len(mask_data)):
                    mask_np = mask_data[i].cpu().numpy()
                    mask_np = np.clip(mask_np * 255, 0, 255).astype(np.uint8)
                    img = Image.fromarray(mask_np, mode='L')
                    buffered = BytesIO()
                    img.save(buffered, format="PNG")
                    img_b64 = base64.b64encode(buffered.getvalue()).decode()
                    
                    filename = f"{filename_prefix}_mask_{timestamp}_{i+1:03d}.png"
                    image_data_list.append({
                        "filename": filename,
                        "data": img_b64,
                        "format": "png"
                    })
                send_save_event("pix_save_auto_images", {
                    "images": image_data_list,
                    "type": "mask"
                }, custom_path)
                return (mask,)
                
            else:
                return (None,)
            
        except Exception as e:
            PromptServer.instance.send_sync("pix_save_error", {"message": str(e)})
            return (None,)


# =============================================================================
# NODE 2: Pix Save Image - Dedicated image download node
# =============================================================================
class PixSaveImage:
    """Save images to your local PC instead of cloud storage."""
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
            },
            "optional": {
                "custom_path": ("STRING", {"default": ""}),
                "filename_prefix": ("STRING", {"default": "pix_image"}),
                "file_format": (["PNG", "JPEG", "WEBP"], {"default": "PNG"}),
                "quality": ("INT", {"default": 95, "min": 1, "max": 100}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("images",)
    FUNCTION = "save_image"
    CATEGORY = "Pix_Save"
    OUTPUT_NODE = True

    def save_image(self, images, custom_path="", filename_prefix="pix_image", file_format="PNG", quality=95):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_data_list = []
            
            for i in range(len(images)):
                img_b64 = tensor_to_base64_image(images[i], file_format, quality)
                filename = f"{filename_prefix}_{timestamp}_{i+1:03d}.{file_format.lower()}"
                image_data_list.append({
                    "filename": filename,
                    "data": img_b64,
                    "format": file_format.lower()
                })
            
            send_save_event("pix_save_image", {
                "images": image_data_list
            }, custom_path)
            
            return (images,)
            
        except Exception as e:
            PromptServer.instance.send_sync("pix_save_error", {"message": str(e)})
            return (images,)


# =============================================================================
# NODE 3: Pix Save Video - Dedicated video download node with FPS & audio
# =============================================================================
class PixSaveVideo:
    """Save videos to your local PC with configurable FPS and audio."""
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),  # Frame sequence as image batch
            },
            "optional": {
                "custom_path": ("STRING", {"default": ""}),
                "filename_prefix": ("STRING", {"default": "pix_video"}),
                "fps": ("FLOAT", {"default": 24.0, "min": 1.0, "max": 120.0, "step": 0.5}),
                "audio": ("AUDIO",),
                "codec": (["mp4v", "avc1", "XVID"], {"default": "mp4v"}),
                "quality": ("INT", {"default": 95, "min": 1, "max": 100}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("images",)
    FUNCTION = "save_video"
    CATEGORY = "Pix_Save"
    OUTPUT_NODE = True

    def save_video(self, images, custom_path="", filename_prefix="pix_video", fps=24.0, audio=None, codec="mp4v", quality=95):
        try:
            import cv2
            import tempfile
            import os
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{filename_prefix}_{timestamp}.mp4"
            
            # Convert frames
            frames = []
            for i in range(len(images)):
                img_numpy = 255. * images[i].cpu().numpy()
                img = np.clip(img_numpy, 0, 255).astype(np.uint8)
                frames.append(img)
            
            height, width = frames[0].shape[:2]
            
            # Create temporary video file
            with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
                tmp_path = tmp.name
            
            fourcc = cv2.VideoWriter_fourcc(*codec)
            out = cv2.VideoWriter(tmp_path, fourcc, fps, (width, height))
            
            for frame in frames:
                frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                out.write(frame_bgr)
            out.release()
            
            # Read video file as base64
            with open(tmp_path, 'rb') as f:
                video_b64 = base64.b64encode(f.read()).decode()
            os.remove(tmp_path)
            
            # Handle audio if provided
            audio_b64 = None
            if audio is not None:
                if isinstance(audio, dict) and "waveform" in audio:
                    # Save audio separately or embed - for now send alongside
                    import torchaudio
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_audio:
                        tmp_audio_path = tmp_audio.name
                    waveform = audio["waveform"]
                    sample_rate = audio.get("sample_rate", 44100)
                    if isinstance(waveform, torch.Tensor):
                        torchaudio.save(tmp_audio_path, waveform.squeeze(0), sample_rate)
                    with open(tmp_audio_path, 'rb') as f:
                        audio_b64 = base64.b64encode(f.read()).decode()
                    os.remove(tmp_audio_path)
            
            send_save_event("pix_save_video", {
                "filename": filename,
                "data": video_b64,
                "format": "mp4",
                "fps": fps,
                "audio": audio_b64
            }, custom_path)
            
            return (images,)
            
        except Exception as e:
            PromptServer.instance.send_sync("pix_save_error", {"message": str(e)})
            return (images,)


# =============================================================================
# NODE 4: Pix Save Latent - Download latent representations as images
# =============================================================================
class PixSaveLatent:
    """Save latent tensors as preview images to your local PC."""
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "latent": ("LATENT",),
            },
            "optional": {
                "custom_path": ("STRING", {"default": ""}),
                "filename_prefix": ("STRING", {"default": "pix_latent"}),
                "file_format": (["PNG", "JPEG"], {"default": "PNG"}),
            }
        }
    
    RETURN_TYPES = ("LATENT",)
    RETURN_NAMES = ("latent",)
    FUNCTION = "save_latent"
    CATEGORY = "Pix_Save"
    OUTPUT_NODE = True

    def save_latent(self, latent, custom_path="", filename_prefix="pix_latent", file_format="PNG"):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            samples = latent["samples"]
            image_data_list = []
            
            for i in range(len(samples)):
                # Normalize latent for visualization
                sample = samples[i]
                sample = (sample - sample.min()) / (sample.max() - sample.min() + 1e-8)
                sample = sample.mean(dim=0)  # Average channels
                sample = sample.unsqueeze(-1).repeat(1, 1, 3)  # To RGB
                
                img_numpy = 255. * sample.cpu().numpy()
                img = Image.fromarray(np.clip(img_numpy, 0, 255).astype(np.uint8))
                buffered = BytesIO()
                if file_format == "PNG":
                    img.save(buffered, format="PNG")
                else:
                    img.save(buffered, format="JPEG", quality=95)
                img_b64 = base64.b64encode(buffered.getvalue()).decode()
                
                filename = f"{filename_prefix}_{timestamp}_{i+1:03d}.{file_format.lower()}"
                image_data_list.append({
                    "filename": filename,
                    "data": img_b64,
                    "format": file_format.lower()
                })
            
            send_save_event("pix_save_latent", {
                "images": image_data_list
            }, custom_path)
            
            return (latent,)
            
        except Exception as e:
            PromptServer.instance.send_sync("pix_save_error", {"message": str(e)})
            return (latent,)


# =============================================================================
# NODE 5: Pix Save Mask - Download mask tensors as images
# =============================================================================
class PixSaveMask:
    """Save mask tensors as grayscale images to your local PC."""
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "mask": ("MASK",),
            },
            "optional": {
                "custom_path": ("STRING", {"default": ""}),
                "filename_prefix": ("STRING", {"default": "pix_mask"}),
                "invert": ("BOOLEAN", {"default": False}),
            }
        }
    
    RETURN_TYPES = ("MASK",)
    RETURN_NAMES = ("mask",)
    FUNCTION = "save_mask"
    CATEGORY = "Pix_Save"
    OUTPUT_NODE = True

    def save_mask(self, mask, custom_path="", filename_prefix="pix_mask", invert=False):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_data_list = []
            
            # Handle different mask shapes
            if len(mask.shape) == 2:
                mask = mask.unsqueeze(0)
            
            for i in range(len(mask)):
                mask_np = mask[i].cpu().numpy()
                if invert:
                    mask_np = 1.0 - mask_np
                
                mask_np = np.clip(mask_np * 255, 0, 255).astype(np.uint8)
                img = Image.fromarray(mask_np, mode='L')
                buffered = BytesIO()
                img.save(buffered, format="PNG")
                img_b64 = base64.b64encode(buffered.getvalue()).decode()
                
                filename = f"{filename_prefix}_{timestamp}_{i+1:03d}.png"
                image_data_list.append({
                    "filename": filename,
                    "data": img_b64,
                    "format": "png"
                })
            
            send_save_event("pix_save_mask", {
                "images": image_data_list
            }, custom_path)
            
            return (mask,)
            
        except Exception as e:
            PromptServer.instance.send_sync("pix_save_error", {"message": str(e)})
            return (mask,)
