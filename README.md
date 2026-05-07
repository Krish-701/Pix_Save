# 📷 Pix Save - ComfyUI Local Download Nodes

A set of ComfyUI custom nodes that let you **download generated images, videos, latents, and masks directly to your local Windows PC** instead of saving them in cloud storage.

> **Use Case:** You run ComfyUI on a cloud server (Google Colab, RunPod, etc.) but want the outputs saved to your **local machine automatically**.

---

## 🚀 Nodes Included

| Node | Description |
|------|-------------|
| **📷 Pix Save Auto** | Universal passthrough node. Connect ANY output and it will auto-detect type and download it. |
| **📷 Pix Save Image** | Dedicated image download node. Supports PNG, JPEG, WEBP formats. |
| **🎥 Pix Save Video** | Video download node. Input frame sequence + optional audio. Configurable FPS & codec. |
| **🔗 Pix Save Latent** | Download latent tensors as preview images. |
| **🖼️ Pix Save Mask** | Download mask tensors as grayscale PNG images. |

---

## ⚙️ How It Works

```
Cloud ComfyUI Server
    │
    ▲  [Generated Image/Video]
    │
 Pix Save Node (Python Backend)
    │
    ▼  base64 encode + send via WebSocket
    │
 Your Browser (JavaScript Frontend)
    │
    ▼  Auto-download to your local PC!
```

The node sends data via WebSocket to your browser, which then triggers a file download to your **local machine's default Downloads folder**.

---

## 📂 Path Options

Every node has a **`custom_path`** input:

- **Leave empty (default):** Auto-downloads to your browser's default Downloads folder.
- **Enter a custom path:** Opens a "Save As" dialog so you can choose where to save.

---

## 📤 Installation

### Method 1: ComfyUI Manager
1. Open ComfyUI Manager
2. Click "Install via Git URL"
3. Paste your repository URL

### Method 2: Manual
1. Copy the `Pix_Save` folder to your `ComfyUI/custom_nodes/` directory
2. Restart ComfyUI

---

## 📝 Usage Examples

### Save Images Locally
```
[KSampler] → [VAE Decode] → [📷 Pix Save Image] → (auto-downloads to your PC!)
```

### Save Videos Locally
```
[AnimateDiff] → [Frame Sequence] → [🎥 Pix Save Video]
                                    │
                              [Audio] (optional)
```

### Universal Auto-Save
```
[Any Node Output] → [📷 Pix Save Auto] → (auto-detects & downloads)
```

---

## 🔧 Requirements

- ComfyUI
- Modern browser with WebSocket support (Chrome, Firefox, Edge)
- For video: `opencv-python` (cv2) installed

---

## 📋 License

MIT License
