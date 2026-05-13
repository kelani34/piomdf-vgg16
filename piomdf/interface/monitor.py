"""
PIOMDF - Platform Independent Obfuscated Malware Detection Framework
Component 5: Analyst Interface & Real-time Monitoring (Directory Monitor)
"""

import os
import time
import shutil
import logging
from pathlib import Path
from watchdog.observers import Observer # type: ignore
from watchdog.events import FileSystemEventHandler # type: ignore

# Setup basic logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("PIOMDF_Monitor")

# Note: In a fully integrated system, the handler would import the models and preprocessor here.
# For modularity, we define the structure of the Handler.

class QuarantineHandler(FileSystemEventHandler):
    def __init__(self, quarantine_dir: str, reports_dir: str, scan_callback=None):
        self.quarantine_dir = Path(quarantine_dir)
        self.reports_dir = Path(reports_dir)
        self.scan_callback = scan_callback
        
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def on_created(self, event):
        if event.is_directory:
            return
            
        filepath = event.src_path
        logger.info(f"New file detected: {filepath}")
        
        # Wait a moment to ensure file is fully written to disk
        time.sleep(1)
        
        try:
            if self.scan_callback:
                results = self.scan_callback(filepath)
                
                # Auto Quarantine
                if results.get("classification") == "Malicious":
                    self.quarantine_file(filepath)
                    logger.warning(f"MALICIOUS FILE QUARANTINED: {filepath}")
                else:
                    logger.info(f"File scanned and verified safe: {filepath}")
                    
        except Exception as e:
            logger.error(f"Error scanning {filepath}: {e}")

    def quarantine_file(self, filepath: str) -> str:
        src = Path(filepath)
        dst = self.quarantine_dir / src.name
        
        # In case of duplicate names
        counter = 1
        while dst.exists():
            dst = self.quarantine_dir / f"{src.stem}_{counter}{src.suffix}"
            counter += 1
            
        shutil.move(str(src), str(dst))
        return str(dst)


def quarantine_file(filepath: str, quarantine_dir: str) -> str:
    """Move a file into `quarantine_dir`, preserving the duplicate-name policy."""
    handler = QuarantineHandler(quarantine_dir=quarantine_dir, reports_dir=quarantine_dir)
    return handler.quarantine_file(filepath)


def start_monitoring(target_dir: str, quarantine_dir: str, reports_dir: str, scan_callback=None):
    """
    Starts the watchdog observer on the target_dir.
    """
    if scan_callback is None:
        from piomdf.detection.predictor import scan_binary

        scan_callback = scan_binary

    event_handler = QuarantineHandler(quarantine_dir, reports_dir, scan_callback)
    observer = Observer()
    observer.schedule(event_handler, target_dir, recursive=False)
    
    logger.info(f"Starting PIOMDF Real-Time Monitor on: {target_dir}")
    logger.info(f"Quarantine directory: {quarantine_dir}")
    
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Monitor stopped by user.")
    observer.join()
