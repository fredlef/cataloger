import os, sys, time, pathlib, argparse, gc, hashlib
import pandas as pd
from PIL import Image
from urllib.parse import quote

Image.MAX_IMAGE_PIXELS = None

from stl import mesh
import numpy as np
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
        root.geometry("520x380")
        root.resizable(False, False)
        
        folder_var = tk.StringVar(value=str(pathlib.Path.cwd()))
        img_px_var = tk.StringVar(value="320")
        stl_px_var = tk.StringVar(value="256")
        max_faces_var = tk.StringVar(value="250000")
        stl_sample_var = tk.StringVar(value="20000")
        
        def pick_folder():
            folder = filedialog.askdirectory(title="Select the TOP-LEVEL folder to catalog")
            if folder:
                folder_var.set(folder)
                # Update button text with truncated path if too long
                display_path = folder
                if len(display_path) > 40:
                    display_path = "..." + display_path[-37:]
                folder_button.config(text=display_path)
        
        tk.Label(root, text="📁 Folder:").grid(row=0, column=0, sticky='w', padx=15, pady=12)
        
        # BUTTON that shows and selects the folder - intuitive click target!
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
        
        def on_ok():
            try:
                root.config_result = {
                    'folder': pathlib.Path(folder_var.get()).resolve(),
                    'img_thumb_px': int(img_px_var.get() or 320),
                    'stl_thumb_px': int(stl_px_var.get() or 256),
                    'max_faces': int(max_faces_var.get() or 250000),
                    'stl_sample': int(stl_sample_var.get() or 20000),
                }
            except ValueError:
                root.config_result = None
            root.destroy()
        
        def on_cancel():
            root.config_result = None
            root.destroy()
        
        btn_frame = tk.Frame(root)
        btn_frame.grid(row=5, column=0, columnspan=3, pady=25)
        tk.Button(btn_frame, text="Cancel", command=on_cancel, width=12, bg='#f3f4f6').pack(side='left', padx=10)
        # FIXED: Removed fg='white' so text is always visible
        tk.Button(btn_frame, text="Create Catalog", command=on_ok, width=12, bg='#10b981').pack(side='left', padx=10)
        
        root.eval('tk::PlaceWindow . center')
        root.mainloop()
        return getattr(root, 'config_result', None)
    except Exception:
        return None

def file_url(p: pathlib.Path) -> str:
    return "file:///" + quote(str(p.as_posix()))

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

        if sample is not None and nfaces > sample:
            print(f"    -> Sampling {sample} faces from {nfaces}...")
            idx = np.random.choice(nfaces, size=sample, replace=False)
            faces = faces[idx, :, :]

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
            fig.savefig(thumb_path, bbox_inches='tight', pad_inches=0, transparent=True)
            plt.close(fig)
        
        gc.collect()
        print(f"    -> Success")
        return True
        
    except Exception as e:
        print(f"    -> Failed: {type(e).__name__}")
        try:
            img = Image.new("RGBA", (px, px), (240, 240, 245, 255))
            img.save(thumb_path)
        except Exception:
            pass
        return False

def image_to_thumbnail(img_path: pathlib.Path, thumb_path: pathlib.Path, px=320):
    try:
        img = Image.open(img_path)
        img.thumbnail((px, px))
        img.save(thumb_path)
        return True
    except Exception:
        return False

def build_catalog(ROOT: pathlib.Path, exts=None,
                  img_thumb_px=320, stl_thumb_px=320,
                  make_thumbs=True, skip_stl_thumbs=False,
                  images_only_thumbs=False, max_thumbs=None, max_faces=300_000,
                  exclude_names=None, skip_hidden=True,
                  stl_elev=20, stl_azim=35, stl_sample=None, stl_max_abs=1e6):
    if exts is None:
        exts = {".stl", ".STL", ".jpg", ".jpeg", ".JPG", ".JPEG", ".png", ".PNG", ".webp", ".WEBP", ".gif", ".GIF", ".tif", ".tiff", ".TIF", ".TIFF"}
    if exclude_names is None:
        exclude_names = set()
    exclude_names = set(exclude_names) | {"_catalog_out", "thumbnails"}

    OUT_DIR = ROOT / "_catalog_out"
    THUMBS_DIR = OUT_DIR / "thumbnails"
    OUT_DIR.mkdir(exist_ok=True, parents=True)
    THUMBS_DIR.mkdir(exist_ok=True, parents=True)

    rows = []
    thumbs_done = 0
    file_count = 0

    for dirpath, dirnames, filenames in os.walk(ROOT):
        pruned = []
        for d in list(dirnames):
            if d in exclude_names or (skip_hidden and d.startswith('.')):
                continue
            pruned.append(d)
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
            kind = "STL" if ext.lower() == ".stl" else "IMAGE"
            try:
                stat = fpath.stat()
                size = stat.st_size
                mtime = stat.st_mtime
            except Exception:
                print(f"    -> Skipped: Could not stat file")
                continue

            stem = fpath.stem
            short_hash = hashlib.md5(rel.encode("utf-8")).hexdigest()[:8]
            thumb_name = f"{stem}__{short_hash}.png"
            thumb_path = THUMBS_DIR / thumb_name

            thumb_rel = ""
            thumb_link = ""

            should_make_thumb = make_thumbs and (max_thumbs is None or thumbs_done < max_thumbs)
            
            if should_make_thumb:
                if kind == "STL":
                    if not (skip_stl_thumbs or images_only_thumbs):
                        ok = stl_to_thumbnail(
                            fpath, thumb_path,
                            px=stl_thumb_px, max_faces=max_faces,
                            elev=stl_elev, azim=stl_azim,
                            sample=stl_sample, max_abs=stl_max_abs
                        )
                        if ok:
                            thumb_rel = safe_rel(thumb_path, ROOT)
                            thumb_link = file_url(thumb_path)
                            thumbs_done += 1
                else:
                    ok = image_to_thumbnail(fpath, thumb_path, px=img_thumb_px)
                    if ok:
                        thumb_rel = safe_rel(thumb_path, ROOT)
                        thumb_link = file_url(thumb_path)
                        thumbs_done += 1

            rows.append({
                "name": stem,
                "type": kind,
                "relative_path": rel,
                "file_link": file_url(fpath),
                "thumbnail_path": thumb_rel,
                "thumbnail_link": thumb_link,
                "size_bytes": size,
                "size": human_size(size),
                "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime)),
                "Comments": "",
            })

    df = pd.DataFrame(rows).sort_values(["type","name"]).reset_index(drop=True)

    # Build lookup dictionary for cross-linking
    stl_lookup = {}
    image_lookup = {}
    for _, row in df.iterrows():
        dir_path = str(pathlib.Path(row['relative_path']).parent).lower()
        stem_lower = row['name'].lower()
        if row['type'] == 'STL':
            stl_lookup[(dir_path, stem_lower)] = row['file_link']
        else:
            image_lookup[(dir_path, stem_lower)] = row['file_link']

    csv_path = OUT_DIR / "catalog.csv"
    df.to_csv(csv_path, index=False)

    def make_hyperlink(url, text):
        url = url.replace('"','""')
        text = text.replace('"','""')
        return f'=HYPERLINK("{url}","{text}")'

    xlsx_path = OUT_DIR / "catalog.xlsx"
    df_x = df.copy()
    df_x["file"] = [make_hyperlink(u, "Open") for u in df_x["file_link"]]
    df_x["thumb"] = [make_hyperlink(u, "Preview") for u in df_x["thumbnail_link"]]
    cols = ["name","type","relative_path","size","modified","Comments","file","thumb","thumbnail_path"]
    df_x[cols].to_excel(xlsx_path, index=False)

    html_path = OUT_DIR / "gallery.html"
    cards = []
    for r in df.to_dict(orient="records"):
        comments = (r.get("Comments") or "").strip()
        comments_html = f"<div class=\"comments\"><b>Comments:</b> {comments}</div>" if comments else ""
        img_src = r['thumbnail_link'] if r['thumbnail_link'] else ""
        img_tag = f'<img loading="lazy" src="{img_src}" alt="{r["name"]}">' if img_src else '<div class="noimg">No thumbnail</div>'
        
        cross_link_html = ""
        dir_path = str(pathlib.Path(r['relative_path']).parent).lower()
        stem_lower = r['name'].lower()
        
        if r['type'] == 'IMAGE':
            stl_url = stl_lookup.get((dir_path, stem_lower))
            if stl_url:
                cross_link_html = f'<div class="cross-link stl-link"><a href="{stl_url}">🔗 STL File</a></div>'
        else:  # STL
            img_url = image_lookup.get((dir_path, stem_lower))
            if img_url:
                cross_link_html = f'<div class="cross-link img-link"><a href="{img_url}">🖼️ Image File</a></div>'
        
        if r['thumbnail_link']:
            thumb_html = f'<a href="{r["thumbnail_link"]}">Open thumbnail</a>'
        else:
            thumb_html = 'No thumbnail'
        
        cards.append(f"""
        <div class="card">
          <a href="{r['file_link']}">{img_tag}</a>
          <div class="meta">
            <div class="title">{r['name']} <span class="tag">{r['type']}</span></div>
            <div class="sub">{r['relative_path']} · {r['size']} · {r['modified']}</div>
            <div><a href="{r['file_link']}">Open file</a> · {thumb_html}</div>
            {comments_html}
            {cross_link_html}
          </div>
        </div>
        """)
    
    html = f"""
    <!doctype html>
    <meta charset="utf-8">
    <title>Catalog – {ROOT.name}</title>
    <style>
    body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }}
    .wrap {{ display: grid; grid-template-columns: repeat(auto-fill,minmax(260px,1fr)); gap: 16px; }}
    .card {{ border: 1px solid #e5e7eb; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,.04); background: #fff; }}
    .card img {{ width: 100%; height: 200px; object-fit: contain; background: #f8fafc; }}
    .noimg {{ width: 100%; height: 200px; display:flex; align-items:center; justify-content:center; background:#f3f4f6; color:#6b7280; font-size:12px; }}
    .meta {{ padding: 10px 12px 14px; }}
    .title {{ font-weight: 600; display:flex; align-items:center; gap:8px }}
    .tag {{ font-size: 12px; background: #eef2ff; color:#3730a3; padding:2px 6px; border-radius: 6px; }}
    .sub {{ color:#6b7280; font-size: 13px; margin: 4px 0 6px; }}
    .comments {{ color:#111827; font-size: 13px; margin-top: 6px; }}
    .cross-link {{ margin-top: 8px; font-size: 13px; }}
    .cross-link a {{ color: #2563eb; text-decoration: none; font-weight: 500; }}
    .cross-link a:hover {{ text-decoration: underline; }}
    .stl-link a {{ color: #dc2626; }}
    .img-link a {{ color: #059669; }}
    </style>
    <h1>Catalog: {ROOT}</h1>
    <p>Total items: {len(df)}</p>
    <div class="wrap">
    {''.join(cards)}
    </div>
    """
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    return OUT_DIR, csv_path, xlsx_path, html_path, len(df)

def parse_args():
    p = argparse.ArgumentParser(description="Catalog STL + images with GUI or CLI options.")
    p.add_argument("folder", nargs="?", help="Top-level folder (optional if using GUI).")
    p.add_argument("--nogui", action="store_true", help="Skip GUI; use CLI args or cwd.")
    p.add_argument("--img-thumb-px", type=int, default=320, help="Thumbnail size for images (default 320).")
    p.add_argument("--stl-thumb-px", type=int, default=256, help="Thumbnail size for STL renders (default 256).")
    p.add_argument("--no-thumbs", action="store_true", help="Skip generating thumbnails.")
    p.add_argument("--skip-stl-thumbs", action="store_true", help="Do not render thumbnails for STL files.")
    p.add_argument("--images-only-thumbs", action="store_true", help="Only generate thumbnails for image files (not STL).")
    p.add_argument("--max-thumbs", type=int, default=None, help="Maximum number of thumbnails to generate (cap).")
    p.add_argument("--max-faces", type=int, default=250000, help="Skip STL thumbnails if face count exceeds this.")
    p.add_argument("--exclude", type=str, default="", help="Comma-separated folder names to exclude (in addition to _catalog_out,thumbnails).")
    p.add_argument("--no-skip-hidden", action="store_true", help="Do not skip hidden files/folders (those starting with .).")
    p.add_argument("--stl-elev", type=int, default=20, help="STL camera elevation (degrees).")
    p.add_argument("--stl-azim", type=int, default=35, help="STL camera azimuth (degrees).")
    p.add_argument("--stl-sample", type=int, default=20000, help="Randomly sample at most this many faces from STL for thumbnail.")
    p.add_argument("--stl-max-abs", type=float, default=1e6, help="Reject STL if any coordinate abs() exceeds this number.")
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
        stl_max_abs=args.stl_max_abs
    )
    print("\n" + "=" * 60)
    print("Done.")
    print("Output folder:", OUT_DIR)
    print("Created:", csv_path.name, xlsx_path.name, html_path.name)
    print("Total items:", nrows)

if __name__ == "__main__":
    main()