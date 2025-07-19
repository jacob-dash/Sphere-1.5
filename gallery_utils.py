import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict

def scan_doujin_folder(folder_path: str) -> Dict:
    """
    Scan a single doujin folder and return metadata (folder name, cover image, etc).
    """
    try:
        images = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        images.sort()
        cover = images[0] if images else None
        return {
            'folder': os.path.basename(folder_path),
            'cover': cover,
            'image_count': len(images),
            'path': folder_path
        }
    except Exception as e:
        return {
            'folder': os.path.basename(folder_path),
            'cover': None,
            'image_count': 0,
            'path': folder_path,
            'error': str(e)
        }

def scan_doujin_gallery_multithreaded(gallery_root: str, max_workers: int = 10) -> List[Dict]:
    """
    Scan all doujin folders in the gallery root using multithreading.
    Returns a list of metadata dicts for each doujin.
    """
    doujin_folders = [os.path.join(gallery_root, d) for d in os.listdir(gallery_root)
                      if os.path.isdir(os.path.join(gallery_root, d))]
    results = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_folder = {executor.submit(scan_doujin_folder, folder): folder for folder in doujin_folders}
        for future in as_completed(future_to_folder):
            result = future.result()
            results.append(result)
    return results
