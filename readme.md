# 🗂️ Cataloger

**Cataloger** is a simple but powerful Python tool for cataloging folders containing STL, GLB and image files.

It scans a chosen root folder (and all subfolders), collecting:
- File names, sizes, and modification dates for images and STL files 
- Links to each file  
- Optional thumbnail previews (for images and 3D models)

Outputs:
- `catalog.csv`
- `catalog.xlsx`
- `gallery.html`
- `a thumbnail folder

---

## 🚀 Features

✅ Works on macOS, Windows, and Linux  
✅ GUI folder picker (no need for command-line paths)  
✅ Optional STL thumbnail rendering  
✅ Image thumbnail creation for JPG/PNG/WebP/TIFF/GIF  
✅ Smart exclusions (`_catalog_out`, hidden folders, etc.)  
✅ Memory-safe handling for large datasets  
✅ Generates a visual HTML gallery

---

## 🧰 Installation

Requires Python 3.9 or greater

Clone this repository:

git clone https://github.com/fredlef/cataloger.git
cd cataloger

python -m venv env
source env/bin/activate   # or on Windows: env\\Scripts\\activate

install the requirements.txt file:  pip install -r requirements.txt

---
To run:  python catalog_gui.py or python catalog_gui_v2.py - this will open a "Create Catalog" screen where you select options for the gallery creation

Create Catalog Configuration Options
When launching the catalog tool, you'll be presented with a configuration dialog to customize how your gallery is built and how 3D models are handled. Below is a breakdown of each setting:
📁 Folder: Select the top-level directory containing your images, STL, GLTF, and GLB files. The tool will recursively scan all subdirectories (excluding _catalog_out and thumbnails folders) to build your interactive gallery.
🖼️ Image Thumbnail Size: Controls the maximum pixel dimension for image thumbnails (default: 320px). Images are scaled proportionally to fit within this square bounding box. Larger values create higher-quality previews but increase gallery load times and disk usage.
📐 STL Thumbnail Size: Sets the render resolution for 3D model thumbnails (default: 256px). This determines the viewport size when generating preview images of STL files using matplotlib's 3D renderer. Higher values produce sharper previews but slow down catalog generation.
🔺 Max STL Faces: Skip generating thumbnails for STL files that exceed this face count (default: 250,000). This prevents crashes on extremely complex models during the batch thumbnail generation phase. The model will still appear in the gallery, just without a preview image.
🎲 STL Sample Size: For large STL files, samples this many faces to create a simplified preview (default: 20,000). This dramatically speeds up thumbnail generation on complex models while still providing a recognizable preview. Models with fewer faces than this value use their full geometry.
💾 Max 3D File Size: Maximum file size in megabytes for the interactive 3D viewer (default: 50MB). Larger files are rejected to prevent browser crashes and long load times. This limit applies to GLTF/GLB files, which are loaded in full by the Three.js viewer. Note: This can be increased for high-VRAM GPUs, but requires careful testing.
![Settings Example](screenshots/settings.png)

Each item in the catalog shows its thumbnail, file name, and metadata.  Each thumbnail provides links to the thumbnail, the image or to the STL file.  If an image in the gallery also has a STL file in the folder with the same name the image will show a link as well to the STL file.  And vice versa if the thumbnail is for a STL file.

![Gallery Example](screenshots/Gallery1.png)
![Gallery Example](screenshots/Gallery2.png)

![3D Viewer Example](screenshots/3D_Viewer.png)


---

Cataloger V2

There have been significant upgrades and improvements in just a short time.

There is now a self contained 3D Viewer that currently reads both STL and GLB files.  The gallery is now opened through a browser.

🚀 TO USE ALL FEATURES:
1. cd /(location where the catalog files are)
2. Run: python -m http.server 8000
3. Open: http://localhost:8000/_catalog_out/gallery.html
   ⚠️ CRITICAL: Do NOT open the HTML file directly!

New star rating system with filter to highlight important files.

Ratings are saved in ratings.json in the output folder
When you regenerate the catalog, existing ratings are preserved.  Star ratings can also be exported and imported.

---




