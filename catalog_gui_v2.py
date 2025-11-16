# catalog_gui_v5_final_complete.py - GPU Memory + Folder Link + Text Wrap Fix + True Fit View + Configurable Vertex Limit
# Save this file and run: python catalog_gui_v5_final_complete.py

import os, sys, time, pathlib, argparse, gc, hashlib, json
import pandas as pd
from PIL import Image
from urllib.parse import quote
import numpy as np

np.random.seed(42)
Image.MAX_IMAGE_PIXELS = None

from stl import mesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

def get_config_gui():
    """Show a GUI dialog to configure all settings."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        
        root = tk.Tk()
        root.title("Create Catalog")
        root.geometry("520x460")
        root.resizable(False, False)
        
        folder_var = tk.StringVar(value=str(pathlib.Path.cwd()))
        img_px_var = tk.StringVar(value="320")
        stl_px_var = tk.StringVar(value="256")
        max_faces_var = tk.StringVar(value="250000")
        stl_sample_var = tk.StringVar(value="20000")
        max_3d_file_mb_var = tk.StringVar(value="50")
        max_3d_vertices_var = tk.StringVar(value="1500000")
        
        def pick_folder():
            folder = filedialog.askdirectory(title="Select the TOP-LEVEL folder to catalog")
            if folder:
                folder_var.set(folder)
                display_path = folder
                if len(display_path) > 40:
                    display_path = "..." + display_path[-37:]
                folder_button.config(text=display_path)
        
        tk.Label(root, text="📁 Folder:").grid(row=0, column=0, sticky='w', padx=15, pady=12)
        
        folder_button = tk.Button(root, text=str(pathlib.Path.cwd())[:40], 
                                 command=pick_folder, width=35, anchor='w',
                                 bg='#f8f9fa', relief='raised', padx=5)
        folder_button.grid(row=0, column=1, columnspan=2, padx=10, pady=12, sticky='we')
        
        tk.Label(root, text="🖼️ Image Thumbnail Size (px):").grid(row=1, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=img_px_var, width=10, font=('Arial', 10)).grid(row=1, column=1, sticky='w', padx=10, pady=8)
        
        tk.Label(root, text="📐 STL Thumbnail Size (px):").grid(row=2, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=stl_px_var, width=10, font=('Arial', 10)).grid(row=2, column=1, sticky='w', padx=10, pady=8)
        
        tk.Label(root, text="🔺 Max STL Faces:").grid(row=3, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=max_faces_var, width=15, font=('Arial', 10)).grid(row=3, column=1, sticky='w', padx=10, pady=8)
        
        tk.Label(root, text="🎲 STL Sample Size:").grid(row=4, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=stl_sample_var, width=15, font=('Arial', 10)).grid(row=4, column=1, sticky='w', padx=10, pady=8)
        
        tk.Label(root, text="💾 Max 3D File Size (MB):").grid(row=5, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=max_3d_file_mb_var, width=10, font=('Arial', 10)).grid(row=5, column=1, sticky='w', padx=10, pady=8)
        
        tk.Label(root, text="🔢 Max 3D Vertices:").grid(row=6, column=0, sticky='w', padx=15, pady=8)
        tk.Entry(root, textvariable=max_3d_vertices_var, width=15, font=('Arial', 10)).grid(row=6, column=1, sticky='w', padx=10, pady=8)
        
        def on_ok():
            try:
                root.config_result = {
                    'folder': pathlib.Path(folder_var.get()).resolve(),
                    'img_thumb_px': int(img_px_var.get() or 320),
                    'stl_thumb_px': int(stl_px_var.get() or 256),
                    'max_faces': int(max_faces_var.get() or 250000),
                    'stl_sample': int(stl_sample_var.get() or 20000),
                    'max_3d_file_mb': int(max_3d_file_mb_var.get() or 50),
                    'max_3d_vertices': int(max_3d_vertices_var.get() or 1500000),
                }
            except ValueError:
                root.config_result = None
            root.destroy()
        
        def on_cancel():
            root.config_result = None
            root.destroy()
        
        btn_frame = tk.Frame(root)
        btn_frame.grid(row=7, column=0, columnspan=3, pady=25)
        tk.Button(btn_frame, text="Cancel", command=on_cancel, width=12, bg='#f3f4f6').pack(side='left', padx=10)
        tk.Button(btn_frame, text="Create Catalog", command=on_ok, width=12, bg='#10b981').pack(side='left', padx=10)
        
        root.update_idletasks()
        width = root.winfo_width()
        height = root.winfo_height()
        x = (root.winfo_screenwidth() // 2) - (width // 2)
        y = (root.winfo_screenheight() // 2) - (height // 2)
        root.geometry(f'{width}x{height}+{x}+{y}')
        
        root.mainloop()
        return getattr(root, 'config_result', None)
    except Exception as e:
        print(f"GUI Error: {e}")
        return None

def relative_to_gallery(target: pathlib.Path, root: pathlib.Path) -> str:
    """Generate URL relative to gallery.html location (ROOT/_catalog_out/)"""
    gallery_dir = root / "_catalog_out"
    
    if target.is_relative_to(gallery_dir):
        rel = target.relative_to(gallery_dir)
        return quote(str(rel.as_posix()))
    else:
        rel = target.relative_to(root)
        return quote("../" + str(rel.as_posix()))

def safe_rel(p: pathlib.Path, root: pathlib.Path) -> str:
    try:
        return str(p.relative_to(root))
    except Exception:
        return str(p)

def human_size(n: int) -> str:
    units = ["B","KB","MB","GB","TB"]
    i = 0; x = float(n)
    while x >= 1024 and i < len(units)-1:
        x /= 1024; i += 1
    return f"{x:.1f} {units[i]}"

def stl_to_thumbnail(stl_path: pathlib.Path, thumb_path: pathlib.Path, px=320, max_faces=300_000,
                     elev=20, azim=35, sample=None, max_abs=1e6):
    """Generate thumbnail for STL file with robust error handling."""
    try:
        print(f"  Processing STL: {stl_path.name}...")
        
        if thumb_path.exists() and thumb_path.stat().st_mtime > stl_path.stat().st_mtime:
            print(f"    -> Using cached thumbnail")
            return True
        
        m = mesh.Mesh.from_file(str(stl_path), calculate_normals=False)
        nfaces = len(m.vectors)

        if nfaces > max_faces:
            print(f"    -> Skipped: {nfaces} faces > max_faces ({max_faces})")
            return False

        faces = np.dstack((m.v0, m.v1, m.v2))
        faces = np.moveaxis(faces, 2, 0)

        if not np.isfinite(faces).all():
            print(f"    -> Skipped: Non-finite coordinates")
            return False
        if (np.abs(faces) > max_abs).any():
            print(f"    -> Skipped: Coordinate exceeded max_abs ({max_abs})")
            return False

        if sample is not None and nfaces > sample and nfaces > 0:
            try:
                print(f"    -> Sampling {sample} faces from {nfaces}...")
                idx = np.random.choice(nfaces, size=sample, replace=False)
                faces = faces[:, idx, :]
            except IndexError as e:
                print(f"    -> Sampling failed: {e}, using full model")
        elif sample is not None and nfaces <= sample:
            print(f"    -> Using all {nfaces} faces (≤ sample size)")

        with np.errstate(over='ignore', invalid='ignore'):
            fig = plt.figure(figsize=(4,4), dpi=max(96, px//4))
            ax = fig.add_subplot(111, projection='3d')
            
            collection = Poly3DCollection(faces, alpha=1.0, linewidths=0.15)
            collection.set_edgecolor((0,0,0,0.12))
            collection.set_facecolor((0.82,0.82,0.88,1.0))
            ax.add_collection3d(collection)

            all_pts = faces.reshape(-1, 3)
            mins = np.nanmin(all_pts, axis=0)
            maxs = np.nanmax(all_pts, axis=0)
            
            if not np.isfinite(mins).all() or not np.isfinite(maxs).all():
                plt.close(fig)
                print(f"    -> Skipped: Degenerate geometry")
                return False

            center = (mins + maxs) / 2.0
            span = float(np.nanmax(maxs - mins)) or 1.0
            
            pad = span * 0.6
            ax.set_xlim(center[0]-pad, center[0]+pad)
            ax.set_ylim(center[1]-pad, center[1]+pad)
            ax.set_zlim(center[2]-pad, center[2]+pad)
            
            ax.view_init(elev=elev, azim=azim)
            ax.axis('off')
            plt.tight_layout(pad=0)
            
            thumb_path.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(thumb_path, bbox_inches='tight', pad_inches=0, transparent=True)
            plt.close(fig)
        
        gc.collect()
        print(f"    -> Success")
        return True
        
    except Exception as e:
        print(f"    -> Failed: {type(e).__name__}: {e}")
        try:
            thumb_path.parent.mkdir(parents=True, exist_ok=True)
            img = Image.new("RGBA", (px, px), (240, 240, 245, 255))
            img.save(thumb_path)
        except Exception:
            pass
        return False

def image_to_thumbnail(img_path: pathlib.Path, thumb_path: pathlib.Path, px=320):
    """Generate thumbnail for image with caching."""
    try:
        if thumb_path.exists() and thumb_path.stat().st_mtime > img_path.stat().st_mtime:
            return True
            
        img = Image.open(img_path)
        img.thumbnail((px, px))
        thumb_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(thumb_path)
        return True
    except Exception as e:
        print(f"    -> Image thumbnail failed: {e}")
        return False

def build_catalog(
    ROOT: pathlib.Path, 
    exts=None,
    img_thumb_px=320, 
    stl_thumb_px=320,
    make_thumbs=True, 
    skip_stl_thumbs=False,
    images_only_thumbs=False, 
    max_thumbs=None, 
    max_faces=300_000,
    exclude_names=None, 
    skip_hidden=True,
    stl_elev=20, 
    stl_azim=35, 
    stl_sample=None, 
    stl_max_abs=1e6,
    max_3d_file_mb=50,
    max_3d_vertices=1500000
):
    # EXTENSIONS NOW INCLUDE GLTF/GLB
    if exts is None:
        exts = {".stl", ".STL", ".gltf", ".GLTF", ".glb", ".GLB",
                ".jpg", ".jpeg", ".JPG", ".JPEG", 
                ".png", ".PNG", ".webp", ".WEBP", ".gif", ".GIF", 
                ".tif", ".tiff", ".TIF", ".TIFF"}
    if exclude_names is None:
        exclude_names = set()
    exclude_names = set(exclude_names) | {"_catalog_out", "thumbnails"}

    OUT_DIR = ROOT / "_catalog_out"
    THUMBS_DIR = OUT_DIR / "thumbnails"
    OUT_DIR.mkdir(exist_ok=True, parents=True)
    THUMBS_DIR.mkdir(exist_ok=True, parents=True)

    # Load existing ratings
    ratings_file = OUT_DIR / "ratings.json"
    existing_ratings = {}
    if ratings_file.exists():
        try:
            with open(ratings_file, 'r', encoding='utf-8') as f:
                existing_ratings = json.load(f)
        except:
            existing_ratings = {}

    rows = []
    thumbs_done = 0
    file_count = 0

    for dirpath, dirnames, filenames in os.walk(ROOT):
        pruned = [d for d in dirnames if d not in exclude_names and not (skip_hidden and d.startswith('.'))]
        dirnames[:] = pruned

        for fname in filenames:
            if skip_hidden and fname.startswith('.'):
                continue
            ext = os.path.splitext(fname)[1]
            if ext not in exts:
                continue
            fpath = pathlib.Path(dirpath) / fname
            if OUT_DIR in fpath.parents:
                continue

            file_count += 1
            print(f"[{file_count}] {fpath.relative_to(ROOT)}")
            
            rel = safe_rel(fpath, ROOT)
            # DETECT FORMAT TYPE
            ext_lower = ext.lower()
            if ext_lower in [".stl"]:
                kind = "STL"
            elif ext_lower in [".gltf", ".glb"]:
                kind = "GLTF"
            else:
                kind = "IMAGE"
                
            try:
                stat = fpath.stat()
                size = stat.st_size
                mtime = stat.st_mtime
            except Exception:
                print(f"    -> Skipped: Could not stat file")
                continue

            stem = fpath.stem
            short_hash = hashlib.md5(rel.encode("utf-8")).hexdigest()[:8]
            item_id = f"{stem}__{short_hash}"
            
            rating = existing_ratings.get(item_id, 0)

            thumb_name = f"{stem}___{short_hash}.png"
            thumb_path = THUMBS_DIR / thumb_name

            thumb_rel = ""
            thumb_link = ""
            
            # NEW: Generate folder link
            folder_link = relative_to_gallery(fpath.parent, ROOT)

            should_make_thumb = make_thumbs and (max_thumbs is None or thumbs_done < max_thumbs)
            
            if should_make_thumb:
                if kind in ["STL", "GLTF"]:
                    if not (skip_stl_thumbs or images_only_thumbs):
                        ok = stl_to_thumbnail(
                            fpath, thumb_path,
                            px=stl_thumb_px, max_faces=max_faces,
                            elev=stl_elev, azim=stl_azim,
                            sample=stl_sample, max_abs=stl_max_abs
                        )
                        if ok:
                            thumb_rel = safe_rel(thumb_path, ROOT)
                            thumb_link = relative_to_gallery(thumb_path, ROOT)
                            thumbs_done += 1
                else:
                    ok = image_to_thumbnail(fpath, thumb_path, px=img_thumb_px)
                    if ok:
                        thumb_rel = safe_rel(thumb_path, ROOT)
                        thumb_link = relative_to_gallery(thumb_path, ROOT)
                        thumbs_done += 1

            rows.append({
                "name": stem,
                "type": kind,
                "relative_path": rel,
                "file_link": relative_to_gallery(fpath, ROOT),
                "folder_link": folder_link,
                "thumbnail_path": thumb_rel,
                "thumbnail_link": thumb_link,
                "size_bytes": size,
                "size": human_size(size),
                "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime)),
                "Comments": "",
                "item_id": item_id,
                "rating": rating,
            })

    df = pd.DataFrame(rows).sort_values(["type","name"]).reset_index(drop=True)

    # Build lookup dictionary for cross-linking
    stl_lookup = {}
    gltf_lookup = {}
    image_lookup = {}
    for _, row in df.iterrows():
        dir_path = str(pathlib.Path(row['relative_path']).parent).lower()
        stem_lower = row['name'].lower()
        if row['type'] == 'STL':
            stl_lookup[(dir_path, stem_lower)] = row['file_link']
        elif row['type'] == 'GLTF':
            gltf_lookup[(dir_path, stem_lower)] = row['file_link']
        else:
            image_lookup[(dir_path, stem_lower)] = row['file_link']

    csv_path = OUT_DIR / "catalog.csv"
    df.to_csv(csv_path, index=False)

    def make_hyperlink(url, text):
        url = url.replace('\\', '/')
        url = url.replace('"','""')
        text = text.replace('"','""')
        return f'=HYPERLINK("{url}","{text}")'

    xlsx_path = OUT_DIR / "catalog.xlsx"
    df_x = df.copy()
    df_x["file"] = [make_hyperlink(u, "Open") for u in df_x["file_link"]]
    df_x["thumb"] = [make_hyperlink(u, "Preview") for u in df_x["thumbnail_link"]]
    cols = ["name","type","relative_path","size","modified","Comments","file","thumb","thumbnail_path"]
    df_x[cols].to_excel(xlsx_path, index=False)

    # FIXED: ratings_data must be defined before js_code
    ratings_data = {row['item_id']: row['rating'] for _, row in df.iterrows()}
    ratings_data['_metadata'] = {
        'generated': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        'total_items': len(df)
    }
    
    # Build cards HTML
    cards = []
    for r in df.to_dict(orient="records"):
        comments = (r.get("Comments") or "").strip()
        comments_html = f"<div class=\"comments\"><b>Comments:</b> {comments}</div>" if comments else ""
        img_src = r['thumbnail_link'] if r['thumbnail_link'] else ""
        img_tag = f'<img loading="lazy" src="{img_src}" alt="{r["name"]}">' if img_src else '<div class="noimg">No thumbnail</div>'
        
        cross_link_html = ""
        view3d_button = ""
        dir_path = str(pathlib.Path(r['relative_path']).parent).lower()
        stem_lower = r['name'].lower()
        
        # Updated cross-linking logic for all 3D formats
        if r['type'] in ['STL', 'GLTF']:
            img_url = image_lookup.get((dir_path, stem_lower))
            if img_url:
                cross_link_html = f'<div class="cross-link img-link"><a href="{img_url}">🖼️ Image</a></div>'
            view3d_button = f'<button class="view-3d-btn" data-model="{r["file_link"]}" data-type="{r["type"].lower()}">🔍 View 3D</button>'
        else:
            stl_url = stl_lookup.get((dir_path, stem_lower))
            gltf_url = gltf_lookup.get((dir_path, stem_lower))
            if stl_url:
                cross_link_html = f'<div class="cross-link stl-link"><a href="{stl_url}">🔗 STL</a></div>'
            elif gltf_url:
                cross_link_html = f'<div class="cross-link gltf-link"><a href="{gltf_url}">🔗 GLTF</a></div>'
        
        if r['thumbnail_link']:
            thumb_html = f'<a href="{r["thumbnail_link"]}">Open thumbnail</a>'
        else:
            thumb_html = 'No thumbnail'
        
        # NEW: Folder link
        folder_html = f'<a href="{r["folder_link"]}" class="folder-link" title="Open containing folder">📁 Open folder</a>'
        
        stars_html = '<div class="rating" data-item-id="{}" data-rating="{}">'.format(r['item_id'], r['rating'])
        for i in range(1, 6):
            active = 'active' if i <= r['rating'] else ''
            stars_html += '<span class="star {}" data-value="{}">★</span>'.format(active, i)
        stars_html += '</div>'
        
        # Format badge color coding
        tag_color = {
            'STL': '#dc2626',
            'GLTF': '#059669',
            'IMAGE': '#3730a3'
        }.get(r['type'], '#6b7280')
        
        # FIXED: Added explicit name-text wrapper for proper wrapping
        cards.append(f"""
        <div class="card" data-item-id="{r['item_id']}" data-rating="{r['rating']}" data-type="{r['type']}">
          <a href="{r['file_link']}">{img_tag}</a>
          <div class="meta">
            <div class="title"><span class="name-text">{r['name']}</span><span class="tag" style="background: {tag_color}; color: white;">{r['type']}</span></div>
            <div class="sub">{r['relative_path']} · {r['size']} · {r['modified']}</div>
            <div class="link-group">
              <a href="{r['file_link']}">Open file</a> · {thumb_html} · {folder_html} · {view3d_button}
            </div>
            <div class="rating-container">
              <label>Rating:</label>
              {stars_html}
            </div>
            {comments_html}
            {cross_link_html}
          </div>
        </div>
        """)
    
    # UPDATED JAVASCRIPT: True Fit View + Configurable Vertex Limit
    js_code = """
<script type="importmap">
{
    "imports": {
        "three": "https://cdn.jsdelivr.net/npm/three@0.155.0/build/three.module.js  ",
        "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.155.0/examples/jsm/  "
    }
}
</script>

<script type="module">
import * as THREE from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const embeddedRatings = """ + json.dumps(ratings_data) + """;
const MAX_3D_FILE_MB = """ + str(max_3d_file_mb) + """;
const MAX_3D_VERTICES = """ + str(max_3d_vertices) + """;

// Global state for viewer management
let animationFrameId = null;
let isViewerOpen = false;
let currentModelUrl = null;
let viewerObjects = null;

// Cross-browser rating logic
let ratings = {};
try {
    const stored = localStorage.getItem('galleryRatings');
    const localRatings = stored ? JSON.parse(stored) : {};
    
    ratings = { ...embeddedRatings };
    delete ratings._metadata;
    
    if (Object.keys(localRatings).length > 0) {
        console.log('Merging localStorage ratings:', Object.keys(localRatings).length);
        Object.assign(ratings, localRatings);
    }
} catch(e) {
    console.error('Rating initialization failed:', e);
    ratings = {};
}

function saveRatings() {
    try {
        localStorage.setItem('galleryRatings', JSON.stringify(ratings));
        console.log('Ratings saved to localStorage');
    } catch(e) {
        console.error('Failed to save ratings:', e);
        if (e.name === 'QuotaExceededError') {
            alert('Storage full! Ratings may not save. Try clearing browser data.');
        }
    }
}

function updateStarDisplay(ratingDiv, rating) {
    const stars = ratingDiv.querySelectorAll('.star');
    stars.forEach((star, index) => {
        star.classList.toggle('active', index < rating);
    });
    ratingDiv.setAttribute('data-rating', rating);
}

function setRating(itemId, value) {
    ratings[itemId] = value;
    const card = document.querySelector(`[data-item-id="${itemId}"]`);
    const ratingDiv = card.querySelector('.rating');
    card.setAttribute('data-rating', value);
    updateStarDisplay(ratingDiv, value);
    saveRatings();
}

function filterGallery(minRating = null, exactRating = null, filterType = 'all') {
    const cards = document.querySelectorAll('.card');
    cards.forEach(card => {
        const rating = parseInt(card.getAttribute('data-rating')) || 0;
        const type = card.getAttribute('data-type');
        
        let show = true;
        if (filterType !== 'all' && type !== filterType) show = false;
        if (exactRating !== null) show = show && rating === exactRating;
        else if (minRating !== null) show = show && rating >= minRating;
        
        card.style.display = show ? '' : 'none';
    });
    
    const visibleCount = document.querySelectorAll('.card:not([style*="display: none"])').length;
    document.getElementById('resultCount').textContent = visibleCount;
}

// Export/Import functionality
function exportRatings() {
    const dataStr = JSON.stringify(ratings, null, 2);
    const blob = new Blob([dataStr], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gallery-ratings-' + new Date().toISOString().slice(0,10) + '.json';
    a.click();
    URL.revokeObjectURL(url);
}

function importRatings(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = (e) => {
            try {
                const imported = JSON.parse(e.target.result);
                if (typeof imported !== 'object' || Array.isArray(imported)) {
                    throw new Error('Invalid format: must be an object');
                }
                Object.keys(imported).forEach(key => {
                    if (typeof key !== 'string' || key.startsWith('_')) {
                        delete imported[key];
                    }
                });
                Object.assign(ratings, imported);
                saveRatings();
                resolve(Object.keys(imported).length);
            } catch(err) {
                reject(err);
            }
        };
        reader.readAsText(file);
    });
}

// 3D Viewer Modal
const viewerModal = document.createElement('div');
viewerModal.innerHTML = `
  <div id="stl-modal" style="display:none; position:fixed; inset:0; background:rgba(0,0,0,0.95); z-index:2000;">
    <button id="close-stl" style="position:absolute; top:20px; right:20px; color:white; background:#374151; border:none; padding:10px 15px; border-radius:6px; cursor:pointer; z-index:2001;">✕ Close</button>
    <button id="fit-view" style="position:absolute; top:20px; right:100px; color:white; background:#059669; border:none; padding:10px 15px; border-radius:6px; cursor:pointer; z-index:2001;">⟲ Fit View</button>
    <div id="stl-viewer" style="width:100%; height:100%; position:relative;">
        <div id="stl-loading" style="color: white; text-align: center; padding-top: 50px; font-size: 18px; position:absolute; top:0; left:0; width:100%; height:100%; background:rgba(0,0,0,0.5); z-index:200;">Loading 3D Model...</div>
    </div>
  </div>
`;
document.body.appendChild(viewerModal);

// NEW: True camera fitting function
function fitCameraToObject(camera, objects, controls) {
    if (!Array.isArray(objects)) objects = [objects];
    
    const box = new THREE.Box3();
    objects.forEach(obj => {
        if (obj && obj.type === 'Scene') {
            obj.traverse(child => {
                if (child.geometry) {
                    box.expandByObject(child);
                }
            });
        } else if (obj && obj.geometry) {
            box.setFromObject(obj);
        }
    });
    
    if (box.isEmpty() || !isFinite(box.min.lengthSq())) {
        console.warn('Cannot fit camera: Invalid bounding box');
        return;
    }
    
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z);
    
    // Calculate distance to fit the whole model in view
    const fov = camera.fov * (Math.PI / 180);
    const aspect = camera.aspect;
    
    const height = 2 * Math.tan(fov / 2) * 1.0;
    const width = height * aspect;
    
    // Calculate required distance (add 20% padding)
    const distance = maxDim / Math.min(height, width) * 1.5;
    
    // ENSURE MINIMUM DISTANCE for tiny models
    const minDistance = 3;
    const finalDistance = Math.max(distance, minDistance);
    
    console.log(`Fitting camera: model size=${maxDim.toFixed(3)}, distance=${finalDistance.toFixed(3)}`);
    
    // Position camera at corner for nice perspective view
    camera.position.set(
        finalDistance * 0.6,
        finalDistance * 0.8,
        finalDistance
    );
    camera.lookAt(center);
    
    // Update controls target to center of model
    controls.target.copy(center);
    controls.update();
}

// Helper to detect format and get appropriate loader
function getLoaderForFormat(url) {
    const ext = url.split('.').pop().toLowerCase();
    if (ext === 'gltf' || ext === 'glb') {
        return { loader: new GLTFLoader(), type: 'GLTF' };
    }
    return { loader: new STLLoader(), type: 'STL' };
}

function getCacheBustedUrl(url) {
    const separator = url.includes('?') ? '&' : '?';
    return `${url}${separator}_t=${Date.now()}`;
}

// ENHANCED 3D VIEWER - MEMORY LEAK & CACHE BUSTER FIXED
function open3DViewer(modelUrl, modelType = null) {
    console.log('Opening 3D viewer for URL:', modelUrl, 'Type:', modelType);
    
    if (isViewerOpen && currentModelUrl === modelUrl) {
        console.warn('Same model already open');
        return;
    }
    
    if (isViewerOpen) {
        console.warn('Viewer already open, closing previous instance...');
        document.getElementById('close-stl').click();
        setTimeout(() => open3DViewer(modelUrl, modelType), 150);
        return;
    }
    
    const modal = document.getElementById('stl-modal');
    const loadingElement = document.getElementById('stl-loading');
    const container = document.getElementById('stl-viewer');
    
    if (!modal || !loadingElement || !container) {
        console.error('Modal elements not found!');
        alert('Viewer initialization error. Please refresh the page.');
        return;
    }
    
    currentModelUrl = modelUrl;
    
    if (!modelType) {
        const ext = modelUrl.split('.').pop().toLowerCase();
        modelType = (ext === 'gltf' || ext === 'glb') ? 'GLTF' : 'STL';
    }
    
    const cacheBustedUrl = getCacheBustedUrl(modelUrl);
    
    fetch(cacheBustedUrl, { method: 'HEAD' }).then(response => {
        const fileSize = parseInt(response.headers.get('content-length') || '0');
        const maxSize = MAX_3D_FILE_MB * 1024 * 1024;
        
        if (fileSize > maxSize) {
            loadingElement.textContent = `❌ File too large: ${(fileSize/1024/1024).toFixed(1)}MB (max: ${MAX_3D_FILE_MB}MB)`;
            loadingElement.style.background = 'rgba(220, 38, 38, 0.7)';
            return;
        }
        
        modal.style.display = 'block';
        loadingElement.style.display = 'block';
        loadingElement.textContent = `Loading ${modelType} Model...`;
        loadingElement.style.background = 'rgba(0,0,0,0.5)';
        
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x222222);
        
        const camera = new THREE.PerspectiveCamera(45, container.clientWidth / container.clientHeight, 0.1, 1000);
        
        const renderer = new THREE.WebGLRenderer({ 
            antialias: true, 
            powerPreference: 'high-performance' 
        });
        renderer.setSize(container.clientWidth, container.clientHeight);
        renderer.outputColorSpace = THREE.SRGBColorSpace;
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        
        const oldCanvas = container.querySelector('canvas');
        if (oldCanvas) oldCanvas.remove();
        
        container.appendChild(renderer.domElement);
        
        const controls = new OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.4);
        scene.add(ambientLight);
        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
        directionalLight.position.set(1, 1, 1);
        directionalLight.castShadow = true;
        scene.add(directionalLight);
        const backLight = new THREE.DirectionalLight(0xffffff, 0.3);
        backLight.position.set(-1, -1, -1);
        scene.add(backLight);
        
        const { loader, type } = getLoaderForFormat(modelUrl);
        let animationRunning = true;
        
        const loadTimeout = setTimeout(() => {
            animationRunning = false;
            loadingElement.textContent = '❌ Loading timeout - file may be too complex';
            loadingElement.style.background = 'rgba(220, 38, 38, 0.7)';
        }, 30000);
        
        loader.load(
            cacheBustedUrl,
            function(result) {
                clearTimeout(loadTimeout);
                
                let geometry, material, mesh;
                let totalVertexCount = 0;
                let sceneObjects = [];
                
                if (type === 'GLTF') {
                    const gltf = result;
                    const root = gltf.scene || gltf;
                    scene.add(root);
                    
                    const boundsBox = new THREE.Box3().setFromObject(root);
                    const center = boundsBox.getCenter(new THREE.Vector3());
                    const size = boundsBox.getSize(new THREE.Vector3());
                    const maxDim = Math.max(size.x, size.y, size.z);
                    
                    root.traverse(object => {
                        if (object.geometry && object.geometry.attributes.position) {
                            totalVertexCount += object.geometry.attributes.position.count;
                        }
                    });
                    
                    console.log(`GLTF loaded: ${totalVertexCount.toLocaleString()} vertices`);
                    
                    if (!isFinite(maxDim) || maxDim === 0) {
                        throw new Error('Invalid bounding box - model may be corrupted');
                    }
                    
                    // NEW: Use configurable vertex limit
                    if (totalVertexCount > MAX_3D_VERTICES) {
                        animationRunning = false;
                        loadingElement.textContent = `❌ Model too complex: ${totalVertexCount.toLocaleString()} vertices (max: ${MAX_3D_VERTICES.toLocaleString()})`;
                        loadingElement.style.background = 'rgba(220, 38, 38, 0.7)';
                        return;
                    }
                    
                    // NEW: Adaptive camera positioning with minimum distance
                    const minCameraDistance = 5;
                    const fov = camera.fov * (Math.PI / 180);
                    const idealDistance = Math.abs(maxDim / Math.sin(fov / 2)) * 2.5;
                    const cameraDistance = Math.max(idealDistance, minCameraDistance);
                    
                    root.position.sub(center);
                    camera.position.set(
                        cameraDistance * 0.6,
                        cameraDistance * 0.8,
                        cameraDistance
                    );
                    camera.lookAt(0, 0, 0);
                    
                    sceneObjects = [root];
                    
                } else {
                    geometry = result;
                    
                    const vertexCount = geometry.attributes.position.count;
                    console.log(`STL loaded: ${vertexCount.toLocaleString()} vertices`);
                    
                    // NEW: Use configurable vertex limit
                    if (vertexCount > MAX_3D_VERTICES) {
                        animationRunning = false;
                        loadingElement.textContent = `❌ Model too complex: ${vertexCount.toLocaleString()} vertices (max: ${MAX_3D_VERTICES.toLocaleString()})`;
                        geometry.dispose();
                        return;
                    }
                    
                    geometry.computeVertexNormals();
                    
                    material = new THREE.MeshStandardMaterial({ 
                        color: 0x10b981,
                        roughness: 0.4,
                        metalness: 0.1
                    });
                    
                    mesh = new THREE.Mesh(geometry, material);
                    mesh.castShadow = true;
                    mesh.receiveShadow = true;
                    scene.add(mesh);
                    
                    const box = new THREE.Box3().setFromObject(mesh);
                    const center = box.getCenter(new THREE.Vector3());
                    const size = box.getSize(new THREE.Vector3());
                    const maxDim = Math.max(size.x, size.y, size.z);
                    
                    if (!isFinite(maxDim) || maxDim === 0) {
                        throw new Error('Invalid bounding box - model may be corrupted');
                    }
                    
                    // NEW: Adaptive camera positioning with minimum distance
                    const minCameraDistance = 5;
                    const fov = camera.fov * (Math.PI / 180);
                    const idealDistance = Math.abs(maxDim / Math.sin(fov / 2)) * 2;
                    const cameraDistance = Math.max(idealDistance, minCameraDistance);
                    
                    mesh.position.sub(center);
                    camera.position.set(
                        cameraDistance * 0.6,
                        cameraDistance * 0.8,
                        cameraDistance
                    );
                    camera.lookAt(0, 0, 0);
                    
                    sceneObjects = [mesh];
                }
                
                controls.update();
                loadingElement.style.display = 'none';
                isViewerOpen = true;
                
                // Store objects for fitting
                viewerObjects = sceneObjects;
                
                const resizeHandler = () => {
                    camera.aspect = container.clientWidth / container.clientHeight;
                    camera.updateProjectionMatrix();
                    renderer.setSize(container.clientWidth, container.clientHeight);
                };
                window.addEventListener('resize', resizeHandler);
                window.currentSTLViewer = { renderer, resizeHandler, scene, camera, controls };
                
                function animate() {
                    if (!animationRunning || !isViewerOpen) {
                        if (animationFrameId) {
                            cancelAnimationFrame(animationFrameId);
                            animationFrameId = null;
                        }
                        return;
                    }
                    animationFrameId = requestAnimationFrame(animate);
                    controls.update();
                    renderer.render(scene, camera);
                }
                animate();
            },
            function(progress) {
                const percent = progress.loaded / progress.total * 100;
                loadingElement.textContent = `Loading: ${percent.toFixed(0)}%`;
            },
            function(error) {
                clearTimeout(loadTimeout);
                animationRunning = false;
                isViewerOpen = false;
                
                let errorMsg = '';
                if (error.message?.includes('404')) {
                    errorMsg = `File not found. Check path: ` + modelUrl;
                } else if (error.message?.includes('parse')) {
                    errorMsg = `${modelType} file appears corrupted or malformed.`;
                } else if (error.message?.includes('CORS')) {
                    errorMsg = 'CORS error. Use HTTP server, not file:// protocol.';
                } else {
                    errorMsg = 'Unknown error. Check browser console (F12).';
                }
                
                loadingElement.textContent = `❌ Failed: ${errorMsg}`;
                loadingElement.style.background = 'rgba(220, 38, 38, 0.7)';
                
                setTimeout(() => {
                    alert(`3D Viewer Error: ${errorMsg}\\n\\nTry reducing model complexity or increasing sample size.`);
                }, 100);
            }
        );
    }).catch(err => {
        console.error('Failed to check file size:', err);
        loadingElement.textContent = '❌ Failed to access file. Check path, CORS, and HTTP server.';
        loadingElement.style.background = 'rgba(220, 38, 38, 0.7)';
        isViewerOpen = false;
    });
}

// Initialize gallery
document.addEventListener('DOMContentLoaded', function() {
    console.log('Gallery initialized. JSON ratings:', Object.keys(embeddedRatings).length - 1, 'Local ratings:', Object.keys(ratings).length);
    console.log('Max 3D file size limit:', MAX_3D_FILE_MB + 'MB');
    console.log('Max 3D vertices limit:', MAX_3D_VERTICES.toLocaleString());
    
    // Apply ratings to cards
    document.querySelectorAll('.card').forEach(card => {
        const itemId = card.getAttribute('data-item-id');
        const rating = ratings[itemId] || 0;
        const ratingDiv = card.querySelector('.rating');
        card.setAttribute('data-rating', rating);
        updateStarDisplay(ratingDiv, rating);
    });
    
    // Star click handlers
    document.querySelectorAll('.star').forEach(star => {
        star.addEventListener('click', function() {
            const ratingDiv = this.closest('.rating');
            const itemId = ratingDiv.getAttribute('data-item-id');
            const value = parseInt(this.getAttribute('data-value'));
            const currentRating = parseInt(ratingDiv.getAttribute('data-rating')) || 0;
            
            if (value === currentRating) {
                setRating(itemId, 0);
            } else {
                setRating(itemId, value);
            }
        });
    });
    
    // Hover effects
    document.querySelectorAll('.rating').forEach(ratingDiv => {
        const stars = ratingDiv.querySelectorAll('.star');
        stars.forEach((star, index) => {
            star.addEventListener('mouseenter', () => {
                stars.forEach((s, i) => {
                    s.classList.toggle('hover', i <= index);
                });
            });
        });
        ratingDiv.addEventListener('mouseleave', () => {
            stars.forEach(s => s.classList.remove('hover'));
        });
    });
    
    // Filter buttons
    const filterButtons = document.querySelectorAll('.filter-btn');
    filterButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            filterButtons.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            
            const minRating = this.hasAttribute('data-min') ? 
                parseInt(this.getAttribute('data-min')) : null;
            const exactRating = this.hasAttribute('data-exact') ? 
                parseInt(this.getAttribute('data-exact')) : null;
            const filterType = document.getElementById('typeFilter').value;
            
            filterGallery(minRating, exactRating, filterType);
        });
    });
    
    // Type filter
    document.getElementById('typeFilter').addEventListener('change', function() {
        const activeFilter = document.querySelector('.filter-btn.active');
        if (activeFilter) {
            activeFilter.click();
        }
    });
    
    // Export ratings button
    const exportBtn = document.createElement('button');
    exportBtn.textContent = '💾 Export Ratings';
    exportBtn.className = 'filter-btn';
    exportBtn.style.marginLeft = '12px';
    exportBtn.onclick = exportRatings;
    document.querySelector('.filter-group').appendChild(exportBtn);
    
    // Import ratings button
    const importInput = document.createElement('input');
    importInput.type = 'file';
    importInput.id = 'importRatings';
    importInput.style.display = 'none';
    importInput.accept = '.json';
    document.body.appendChild(importInput);
    
    const importBtn = document.createElement('button');
    importBtn.textContent = '📁 Import Ratings';
    importBtn.className = 'filter-btn';
    importBtn.style.marginLeft = '4px';
    importBtn.onclick = () => document.getElementById('importRatings').click();
    document.querySelector('.filter-group').appendChild(importBtn);
    
    importInput.onchange = (e) => {
        const file = e.target.files[0];
        if (!file) return;
        importRatings(file).then(count => {
            alert(`Imported ${count} ratings. Page will reload to apply.`);
            location.reload();
        }).catch(err => {
            alert('Import failed: ' + err.message);
        });
    };
    
    // 3D viewer buttons
    document.querySelectorAll('.view-3d-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const modelUrl = this.getAttribute('data-model');
            const modelType = this.getAttribute('data-type');
            console.log('3D button clicked, URL:', modelUrl, 'Type:', modelType);
            open3DViewer(modelUrl, modelType);
        });
    });
    
    // Close button handler
    document.getElementById('close-stl').addEventListener('click', function() {
        const modal = document.getElementById('stl-modal');
        modal.style.display = 'none';
        
        if (animationFrameId) {
            cancelAnimationFrame(animationFrameId);
            animationFrameId = null;
        }
        isViewerOpen = false;
        currentModelUrl = null;
        viewerObjects = null;
        
        if (window.currentSTLViewer) {
            const { renderer, resizeHandler, scene } = window.currentSTLViewer;
            if (resizeHandler) window.removeEventListener('resize', resizeHandler);
            
            if (scene) {
                scene.traverse(object => {
                    if (object.geometry) object.geometry.dispose();
                    if (object.material) {
                        if (Array.isArray(object.material)) {
                            object.material.forEach(material => {
                                if (material.map) material.map.dispose();
                                if (material.normalMap) material.normalMap.dispose();
                                material.dispose();
                            });
                        } else {
                            if (object.material.map) object.material.map.dispose();
                            if (object.material.normalMap) material.normalMap.dispose();
                            object.material.dispose();
                        }
                    }
                });
            }
            
            if (renderer) {
                try {
                    const container = document.getElementById('stl-viewer');
                    const oldCanvas = container.querySelector('canvas');
                    if (oldCanvas) oldCanvas.remove();
                    
                    renderer.dispose();
                    if (renderer.forceContextLoss) {
                        renderer.forceContextLoss();
                    }
                } catch (e) {
                    console.warn('Renderer cleanup warning:', e);
                }
            }
            
            window.currentSTLViewer = null;
        }
    });
    
    // NEW: True Fit View button handler
    document.getElementById('fit-view').addEventListener('click', function() {
        if (window.currentSTLViewer && viewerObjects && viewerObjects.length > 0) {
            const { camera, controls } = window.currentSTLViewer;
            fitCameraToObject(camera, viewerObjects, controls);
        } else {
            console.warn('No model loaded for fitting');
        }
    });
    
    // Initial count
    filterGallery();
});
</script>
    """
    
    # ENHANCED CSS: Fixed text wrapping and added folder link styling
    css_code = """
    <style>
    body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; background: #f9fafb; }
    .controls { background: #f8fafc; padding: 16px; border-radius: 12px; margin-bottom: 24px; border: 1px solid #e5e7eb; }
    .filter-group { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    .filter-group label { font-weight: 500; margin-right: 8px; }
    .filter-btn {
        padding: 6px 12px; border: 1px solid #d1d5db; border-radius: 6px;
        background: white; cursor: pointer; transition: all 0.2s;
    }
    .filter-btn:hover { background: #f3f4f6; }
    .filter-btn.active { background: #10b981; color: white; border-color: #10b981; }
    .type-filter { padding: 6px; border-radius: 6px; border: 1px solid #d1d5db; }
    .wrap { display: grid; grid-template-columns: repeat(auto-fill,minmax(260px,1fr)); gap: 16px; }
    .card { border: 1px solid #e5e7eb; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,.04); background: #fff; transition: transform 0.2s; }
    .card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,.08); }
    .card img { width: 100%; height: 200px; object-fit: contain; background: #f8fafc; }
    .noimg { width: 100%; height: 200px; display:flex; align-items:center; justify-content:center; background:#f3f4f6; color:#6b7280; font-size:12px; }
    .meta { padding: 10px 12px 14px; }
    
    /* FIXED: Enhanced title wrapping for long filenames */
    .title { 
        font-weight: 600; 
        display: flex; 
        align-items: center; 
        gap: 8px; 
        margin-bottom: 4px;
        flex-wrap: nowrap;
        overflow: hidden;
    }
    .name-text {
        word-break: break-all;
        overflow-wrap: anywhere;
        flex: 1 1 auto;
        min-width: 0;
        max-width: calc(100% - 50px);
        white-space: normal;
        line-height: 1.2;
    }
    .tag { 
        font-size: 12px; 
        padding: 2px 6px; 
        border-radius: 6px; 
        font-weight: 500;
        flex-shrink: 0;
        white-space: nowrap;
    }
    
    .sub { color:#6b7280; font-size: 13px; margin: 4px 0 6px; }
    .comments { color:#111827; font-size: 13px; margin-top: 6px; }
    .cross-link { margin-top: 8px; font-size: 13px; }
    .cross-link a { color: #2563eb; text-decoration: none; font-weight: 500; }
    .cross-link a:hover { text-decoration: underline; }
    .stl-link a { color: #dc2626; }
    .gltf-link a { color: #059669; }
    .img-link a { color: #7c3aed; }
    .rating-container { margin-top: 8px; display: flex; align-items: center; gap: 6px; }
    .rating-container label { font-size: 13px; font-weight: 500; color: #374151; }
    .rating { display: inline-flex; gap: 2px; }
    .star { 
        cursor: pointer; color: #d1d5db; font-size: 18px; line-height: 1;
        transition: color 0.2s, transform 0.1s; user-select: none;
    }
    .star.active { color: #fbbf24; }
    .star.hover { color: #f59e0b; }
    .star:hover { transform: scale(1.1); }
    .star:active { transform: scale(0.95); }
    
    /* NEW: Link group container for better spacing */
    .link-group {
        font-size: 13px;
        margin: 6px 0;
    }
    
    /* NEW: Folder link styling */
    .folder-link {
        color: #6b7280;
        text-decoration: none;
        font-weight: 500;
        margin: 0 4px;
    }
    .folder-link:hover {
        color: #374151;
        text-decoration: underline;
    }
    
    .view-3d-btn {
        background: #10b981; color: white; border: none;
        padding: 4px 8px; border-radius: 4px; cursor: pointer;
        font-size: 13px; margin-left: 8px;
    }
    .view-3d-btn:hover { background: #059669; }
    .view-3d-btn:active { background: #047857; }
    </style>
    """
    
    # ==== FIX: Assemble the complete HTML document ====
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>3D Catalog</title>
{css_code}
</head>
<body>
<div class="controls">
  <div class="filter-group">
    <label>Filter:</label>
    <button class="filter-btn" data-exact="1">★</button>
    <button class="filter-btn" data-exact="2">★★</button>
    <button class="filter-btn" data-exact="3">★★★</button>
    <button class="filter-btn" data-exact="4">★★★★</button>
    <button class="filter-btn" data-exact="5">★★★★★</button>
    <button class="filter-btn active" data-min="0">All</button>
    <select id="typeFilter" class="type-filter">
      <option value="all">All Types</option>
      <option value="STL">STL</option>
      <option value="GLTF">GLTF/GLB</option>
      <option value="IMAGE">Images</option>
    </select>
  </div>
</div>
<p style="margin-left: 24px; color:#6b7280;">Showing <span id="resultCount">0</span> items</p>
<div class="wrap">
{''.join(cards)}
</div>
{js_code}
</body>
</html>"""
    
    # ==== END FIX ====
    
    html_path = OUT_DIR / "gallery.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    # Save ratings to JSON file
    try:
        with open(ratings_file, 'w', encoding='utf-8') as f:
            json.dump(ratings_data, f, indent=2)
        print(f"Saved ratings to {ratings_file.name}")
    except Exception as e:
        print(f"Warning: Could not save ratings file: {e}")

    return OUT_DIR, csv_path, xlsx_path, html_path, len(df)

def parse_args():
    p = argparse.ArgumentParser(description="Interactive 3D Catalog (STL, GLTF/GLB, Images) with ratings and 3D viewer.")
    p.add_argument("folder", nargs="?", help="Top-level folder (optional if using GUI).")
    p.add_argument("--nogui", action="store_true", help="Skip GUI; use CLI args or cwd.")
    p.add_argument("--img-thumb-px", type=int, default=320, help="Thumbnail size for images (default 320).")
    p.add_argument("--stl-thumb-px", type=int, default=256, help="Thumbnail size for 3D renders (default 256).")
    p.add_argument("--no-thumbs", action="store_true", help="Skip generating thumbnails.")
    p.add_argument("--skip-stl-thumbs", action="store_true", help="Skip thumbnails for STL/GLTF files.")
    p.add_argument("--images-only-thumbs", action="store_true", help="Only generate thumbnails for image files.")
    p.add_argument("--max-thumbs", type=int, default=None, help="Maximum number of thumbnails to generate (cap).")
    p.add_argument("--max-faces", type=int, default=250000, help="Skip STL thumbnails if face count exceeds this.")
    p.add_argument("--exclude", type=str, default="", help="Comma-separated folder names to exclude.")
    p.add_argument("--no-skip-hidden", action="store_true", help="Do not skip hidden files/folders.")
    p.add_argument("--stl-elev", type=int, default=20, help="3D camera elevation (degrees).")
    p.add_argument("--stl-azim", type=int, default=35, help="3D camera azimuth (degrees).")
    p.add_argument("--stl-sample", type=int, default=20000, help="Sample faces for STL thumbnail generation.")
    p.add_argument("--stl-max-abs", type=float, default=1e6, help="Reject STL if coordinate abs() exceeds this.")
    p.add_argument("--max-3d-file-mb", type=int, default=50, help="Max 3D file size for viewer (MB). Increase for high-VRAM GPUs.")
    p.add_argument("--max-3d-vertices", type=int, default=1500000, help="Max vertices for 3D models in viewer (default 1.5M).")
    return p.parse_args()

def main():
    args = parse_args()
    
    if args.nogui:
        if args.folder:
            ROOT = pathlib.Path(args.folder).resolve()
        else:
            ROOT = pathlib.Path.cwd()
        config = {
            'img_thumb_px': args.img_thumb_px,
            'stl_thumb_px': args.stl_thumb_px,
            'max_faces': args.max_faces,
            'stl_sample': args.stl_sample,
            'max_3d_file_mb': args.max_3d_file_mb,
            'max_3d_vertices': args.max_3d_vertices,
        }
    else:
        if not args.folder:
            config = get_config_gui()
            if config is None:
                print("GUI cancelled or failed. Exiting.")
                sys.exit(0)
            ROOT = config['folder']
        else:
            ROOT = pathlib.Path(args.folder).resolve()
            config = {
                'img_thumb_px': args.img_thumb_px,
                'stl_thumb_px': args.stl_thumb_px,
                'max_faces': args.max_faces,
                'stl_sample': args.stl_sample,
                'max_3d_file_mb': args.max_3d_file_mb,
                'max_3d_vertices': args.max_3d_vertices,
            }
    
    if not ROOT.exists() or not ROOT.is_dir():
        print("Error: folder does not exist or is not a directory:", ROOT)
        sys.exit(2)

    exclude_names = set([s.strip() for s in args.exclude.split(",") if s.strip()])
    print("Cataloging from root:", ROOT)
    print("Settings:", {k: v for k, v in config.items() if k != 'folder'})
    print("=" * 60)
    
    OUT_DIR, csv_path, xlsx_path, html_path, nrows = build_catalog(
        ROOT,
        img_thumb_px=config['img_thumb_px'],
        stl_thumb_px=config['stl_thumb_px'],
        make_thumbs=not args.no_thumbs,
        skip_stl_thumbs=args.skip_stl_thumbs,
        images_only_thumbs=args.images_only_thumbs,
        max_thumbs=args.max_thumbs,
        max_faces=config['max_faces'],
        exclude_names=exclude_names,
        skip_hidden=not args.no_skip_hidden,
        stl_elev=args.stl_elev,
        stl_azim=args.stl_azim,
        stl_sample=config['stl_sample'],
        stl_max_abs=args.stl_max_abs,
        max_3d_file_mb=config['max_3d_file_mb'],
        max_3d_vertices=config['max_3d_vertices']
    )
    print("\n" + "=" * 60)
    print("Done.")
    print("Output folder:", OUT_DIR)
    print("Created:", csv_path.name, xlsx_path.name, html_path.name)
    print("Total items:", nrows)
    
    print("\n" + "=" * 60)
    print("🚀 TO USE ALL FEATURES:")
    print(f"1. cd {ROOT}")
    print(f"2. Run: python -m http.server 8000")
    print(f"3. Open: http://localhost:8000/_catalog_out/gallery.html")
    print("   ⚠️ CRITICAL: Do NOT open the HTML file directly!")
    print("   💡 Tip: Open browser console (F12) to see detailed 3D viewer logs")
    print(f"   🔍 Vertex limit: {config['max_3d_vertices']:,} vertices (STL & GLTF)")
    print(f"   💾 File size limit: {config['max_3d_file_mb']}MB (GLTF/GLB only)")
    print("=" * 60)

if __name__ == "__main__":
    main()