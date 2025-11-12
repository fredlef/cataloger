# 🗂️ Cataloger

**Cataloger** is a simple but powerful Python tool for cataloging folders containing STL and image files.

It scans a chosen root folder (and all subfolders), collecting:
- File names, sizes, and modification dates for images and STL files 
- Links to each file  
- Optional thumbnail previews (for images and STL models)

Outputs:
- `catalog.csv`
- `catalog.xlsx`
- `gallery.html`
- a thumbnail folder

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
To run:  python cataloger_gui.py - this will open a window where you can select a folder by clicking on the folder field and enter in various settings.  Creating thumbnails for STL files is memory intensive.  These settings won't provide a thumbnail for every STL file but are good balance between memory, speed and results.  Change as you see fit.

![Settings Example](screenshots/settings.png)

Each item in the catalog shows its thumbnail, file name, and metadata.  Each thumbnail provides links to the thumbnail, the image or to the STL file.  If an image in the gallery also has a STL file in the folder with the same name the image will show a link as well to the STL file.  And vice versa if the thumbnail is for a STL file.

![Gallery Example](screenshots/gallery_sample.png)


