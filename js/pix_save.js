import { app } from "../../../scripts/app.js";
import { api } from "../../../scripts/api.js";

app.registerExtension({
    name: "Comfy.PixSave",
    async setup() {
        // ================================================================
        // Utility: Base64 to Blob
        // ================================================================
        function base64ToBlob(base64, mimeType) {
            const byteString = atob(base64);
            const ab = new ArrayBuffer(byteString.length);
            const ia = new Uint8Array(ab);
            for (let i = 0; i < byteString.length; i++) {
                ia[i] = byteString.charCodeAt(i);
            }
            return new Blob([ab], { type: mimeType });
        }

        // ================================================================
        // Utility: Trigger file download
        // ================================================================
        function downloadFile(filename, blob) {
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = filename;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            setTimeout(() => URL.revokeObjectURL(url), 1000);
        }

        // ================================================================
        // Utility: Trigger file save dialog (for custom path)
        // ================================================================
        async function saveWithCustomPath(filename, blob) {
            try {
                const handle = await window.showSaveFilePicker({
                    suggestedName: filename,
                    types: [{
                        description: 'All Files',
                        accept: { '*/*': ['.*'] }
                    }]
                });
                const writable = await handle.createWritable();
                await writable.write(blob);
                await writable.close();
                app.ui.dialog.show("Pix Save", `Saved: ${filename}`);
            } catch (err) {
                if (err.name !== 'AbortError') {
                    console.warn("File System Access API failed, falling back to download:", err);
                    downloadFile(filename, blob);
                }
            }
        }

        // ================================================================
        // Handle auto-download vs custom path
        // ================================================================
        async function handleSave(filename, data, mimeType, customPath, autoDownload) {
            const blob = base64ToBlob(data, mimeType);
            
            if (customPath && customPath.trim() !== "" && !autoDownload) {
                await saveWithCustomPath(filename, blob);
            } else {
                downloadFile(filename, blob);
            }
        }

        // ================================================================
        // Event: Pix Save Auto (Universal) - Images
        // ================================================================
        api.addEventListener("pix_save_auto_images", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { images, type } = data;
                
                for (const imageData of images) {
                    const { filename, data: imgData, format } = imageData;
                    await handleSave(filename, imgData, `image/${format}`, custom_path, detail.auto_download);
                }
                
                app.ui.dialog.show("Pix Save Auto", `Downloaded ${images.length} ${type}(s) to your local PC!`);
            } catch (error) {
                console.error("Pix Save Auto error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: Pix Save Auto (Universal) - Generic Data
        // ================================================================
        api.addEventListener("pix_save_auto_data", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { filename, data: fileData, type } = data;
                
                await handleSave(filename, fileData, "application/json", custom_path, detail.auto_download);
                app.ui.dialog.show("Pix Save Auto", `Downloaded ${type} file to your local PC!`);
            } catch (error) {
                console.error("Pix Save Auto error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: Pix Save Image
        // ================================================================
        api.addEventListener("pix_save_image", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { images } = data;
                
                for (const imageData of images) {
                    const { filename, data: imgData, format } = imageData;
                    await handleSave(filename, imgData, `image/${format}`, custom_path, detail.auto_download);
                }
                
                app.ui.dialog.show("Pix Save Image", `Downloaded ${images.length} image(s) to your local PC!`);
            } catch (error) {
                console.error("Pix Save Image error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: Pix Save Video
        // ================================================================
        api.addEventListener("pix_save_video", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { filename, data: videoData, format, fps, audio } = data;
                
                await handleSave(filename, videoData, `video/${format}`, custom_path, detail.auto_download);
                
                let msg = `Downloaded video (${fps} fps) to your local PC!`;
                if (audio) {
                    const audioFilename = filename.replace('.mp4', '_audio.wav');
                    await handleSave(audioFilename, audio, 'audio/wav', custom_path, detail.auto_download);
                    msg += "\nAudio track also downloaded!";
                }
                
                app.ui.dialog.show("Pix Save Video", msg);
            } catch (error) {
                console.error("Pix Save Video error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: Pix Save Latent
        // ================================================================
        api.addEventListener("pix_save_latent", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { images } = data;
                
                for (const imageData of images) {
                    const { filename, data: imgData, format } = imageData;
                    await handleSave(filename, imgData, `image/${format}`, custom_path, detail.auto_download);
                }
                
                app.ui.dialog.show("Pix Save Latent", `Downloaded ${images.length} latent preview(s) to your local PC!`);
            } catch (error) {
                console.error("Pix Save Latent error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: Pix Save Mask
        // ================================================================
        api.addEventListener("pix_save_mask", async ({ detail }) => {
            try {
                const { data, custom_path } = detail;
                const { images } = data;
                
                for (const imageData of images) {
                    const { filename, data: imgData, format } = imageData;
                    await handleSave(filename, imgData, `image/${format}`, custom_path, detail.auto_download);
                }
                
                app.ui.dialog.show("Pix Save Mask", `Downloaded ${images.length} mask(s) to your local PC!`);
            } catch (error) {
                console.error("Pix Save Mask error:", error);
                app.ui.dialog.show("Pix Save Error", `Error: ${error.message}`);
            }
        });

        // ================================================================
        // Event: General Error Handler
        // ================================================================
        api.addEventListener("pix_save_error", ({ detail }) => {
            console.error("Pix Save Error:", detail.message);
            app.ui.dialog.show("Pix Save Error", detail.message);
        });

        console.log("[Pix Save] Extension loaded successfully!");
    }
});
