import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import xml.etree.ElementTree as ET
import os
import threading
import json
from datetime import datetime, timedelta
import shutil
from dataclasses import dataclass
from typing import List, Dict, Optional

# Try to import for faster XML parsing
try:
    from lxml import etree as ET_LXML
    LXML_AVAILABLE = True
except ImportError:
    LXML_AVAILABLE = False

class ModernTheme:
    """Modern dark theme colors and styles"""
    BG_DARK = "#1e1e1e"
    BG_MEDIUM = "#252526"
    BG_LIGHT = "#2d2d30"
    BG_HOVER = "#3e3e42"

    FG_PRIMARY = "#ffffff"
    FG_SECONDARY = "#cccccc"
    FG_DISABLED = "#6a6a6a"

    ACCENT_BLUE = "#007acc"
    ACCENT_BLUE_HOVER = "#1f8ad0"
    ACCENT_GREEN = "#6a9955"
    ACCENT_RED = "#f14c4c"
    ACCENT_ORANGE = "#d47c3a"
    ACCENT_PURPLE = "#9b4d96"

    BORDER_COLOR = "#3e3e42"

    @classmethod
    def apply_theme(cls, root):
        root.configure(bg=cls.BG_DARK)
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure("TFrame", background=cls.BG_DARK)
        style.configure("TLabelframe", background=cls.BG_DARK, foreground=cls.FG_PRIMARY, 
                       bordercolor=cls.BORDER_COLOR, darkcolor=cls.BORDER_COLOR)
        style.configure("TLabelframe.Label", background=cls.BG_DARK, foreground=cls.FG_PRIMARY)
        style.configure("TLabel", background=cls.BG_DARK, foreground=cls.FG_SECONDARY)
        style.configure("TButton", background=cls.BG_MEDIUM, foreground=cls.FG_PRIMARY,
                       bordercolor=cls.BORDER_COLOR, focuscolor=cls.ACCENT_BLUE, borderwidth=1)
        style.map("TButton", background=[('active', cls.BG_HOVER), ('pressed', cls.BG_LIGHT)])
        style.configure("Accent.TButton", background=cls.ACCENT_BLUE, foreground=cls.FG_PRIMARY)
        style.configure("Success.TButton", background=cls.ACCENT_GREEN, foreground=cls.FG_PRIMARY)
        style.configure("Warning.TButton", background=cls.ACCENT_ORANGE, foreground=cls.FG_PRIMARY)
        style.configure("Danger.TButton", background=cls.ACCENT_RED, foreground=cls.FG_PRIMARY)
        style.configure("TEntry", fieldbackground=cls.BG_LIGHT, foreground=cls.FG_PRIMARY,
                       bordercolor=cls.BORDER_COLOR, borderwidth=1)
        style.configure("Treeview", background=cls.BG_MEDIUM, foreground=cls.FG_SECONDARY,
                       fieldbackground=cls.BG_MEDIUM, bordercolor=cls.BORDER_COLOR,
                       borderwidth=1, rowheight=28)
        style.map("Treeview", background=[('selected', cls.ACCENT_BLUE)])
        style.configure("Treeview.Heading", background=cls.BG_LIGHT, foreground=cls.FG_PRIMARY,
                       bordercolor=cls.BORDER_COLOR, borderwidth=1, font=('Segoe UI', 10, 'bold'))
        style.configure("TProgressbar", background=cls.ACCENT_BLUE, troughcolor=cls.BG_MEDIUM)
        style.configure("TScrollbar", background=cls.BG_MEDIUM, troughcolor=cls.BG_DARK)

@dataclass
class BackupInfo:
    filename: str
    path: str
    size: int
    date: datetime
    original_xml_path: str
    reason: str = "manual"

class iTunesBackupManager:
    def __init__(self, backup_root="A:\\Backups"):
        self.backup_root = backup_root
        self.backup_folder = os.path.join(backup_root, "iTunes_Backups")
        self.max_backups = 50
        self.backup_metadata_file = os.path.join(self.backup_folder, "backup_metadata.json")
        self.ensure_backup_dir()

    def ensure_backup_dir(self):
        try:
            os.makedirs(self.backup_folder, exist_ok=True)
        except:
            pass

    def create_backup(self, xml_path: str, reason: str = "manual") -> Optional[str]:
        if not os.path.exists(xml_path):
            return None
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"iTunes_Library_{timestamp}.xml"
            backup_path = os.path.join(self.backup_folder, backup_filename)
            shutil.copy2(xml_path, backup_path)
            file_size = os.path.getsize(backup_path)
            
            backup_info = {
                'filename': backup_filename, 'path': backup_path, 'size': file_size,
                'date': datetime.now().isoformat(), 'original_xml_path': xml_path, 'reason': reason
            }
            self.save_backup_metadata(backup_info)
            self.cleanup_old_backups()
            return backup_path
        except:
            return None

    def save_backup_metadata(self, backup_info: dict):
        metadata = self.load_backup_metadata()
        metadata['backups'].append(backup_info)
        if len(metadata['backups']) > self.max_backups:
            metadata['backups'] = metadata['backups'][-self.max_backups:]
        try:
            with open(self.backup_metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
        except:
            pass

    def load_backup_metadata(self) -> dict:
        if os.path.exists(self.backup_metadata_file):
            try:
                with open(self.backup_metadata_file, 'r') as f:
                    return json.load(f)
            except:
                return {'backups': [], 'last_cleanup': None}
        return {'backups': [], 'last_cleanup': None}

    def get_backups(self) -> List[BackupInfo]:
        metadata = self.load_backup_metadata()
        backups = []
        for backup_data in metadata['backups']:
            backups.append(BackupInfo(
                filename=backup_data['filename'], path=backup_data['path'], size=backup_data['size'],
                date=datetime.fromisoformat(backup_data['date']),
                original_xml_path=backup_data['original_xml_path'], reason=backup_data.get('reason', 'manual')
            ))
        backups.sort(key=lambda x: x.date, reverse=True)
        return backups

    def cleanup_old_backups(self): 
        backups = self.get_backups()
        if len(backups) <= self.max_backups:
            return
        for backup in backups[self.max_backups:]:
            try:
                if os.path.exists(backup.path):
                    os.remove(backup.path)
            except:
                pass

    def restore_backup(self, backup_path: str, target_path: str) -> bool:
        try:
            if os.path.exists(target_path):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                shutil.copy2(target_path, f"{target_path}.pre_restore_{timestamp}")
            shutil.copy2(backup_path, target_path)
            return True
        except:
            return False

    def get_backup_stats(self) -> dict:
        backups = self.get_backups()
        if not backups:
            return {'total_backups': 0, 'total_size': 0, 'oldest': None, 'newest': None}
        total_size = sum(b.size for b in backups)
        return {
            'total_backups': len(backups), 'total_size': total_size,
            'total_size_mb': total_size / (1024 * 1024),
            'oldest': backups[-1].date if backups else None,
            'newest': backups[0].date if backups else None
        }

class DateTrackedLibraryManager:
    def __init__(self):
        self.tracking_db = "tracking_database.json"

    def load_tracking_db(self):
        if os.path.exists(self.tracking_db):
            try:
                with open(self.tracking_db, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_tracking_db(self, db):
        try:
            with open(self.tracking_db, 'w') as f:
                json.dump(db, f, indent=2)
        except: 
            pass

    def get_file_date_added(self, file_path):
        try:
            return datetime.fromtimestamp(os.path.getctime(file_path)).date()
        except:
            return datetime.now().date()

    def was_file_added_today(self, file_path):
        tracking_db = self.load_tracking_db()
        today_str = datetime.now().date().isoformat()
        if file_path in tracking_db.get('processed_files', {}):
            if tracking_db['processed_files'][file_path].get('processed_date') == today_str:
                return True
        # FIX 1: Removed the accidental space in 'added_files'
        if file_path in tracking_db.get('added_files', {}):
            if tracking_db['added_files'][file_path] == today_str:
                return True
        return False

    def filter_new_files_by_date(self, folder_files, library_tracks, lookback_days=None, skip_today_added=True):
        today = datetime.now().date()
        # FIX 2: If lookback_days is None (meaning "All"), remove the date limit entirely
        if lookback_days is None:
            cutoff_date = datetime.min.date()
        else:
            cutoff_date = today - timedelta(days=lookback_days)
        
        itunes_files = set()
        for track in library_tracks.values():
            if 'Location' in track:
                location = track['Location']
                if location.startswith('file://localhost/'):
                    location = location[16:]
                elif location.startswith('file://'):
                    location = location[7:]
                from urllib.parse import unquote
                itunes_files.add(unquote(location))
        
        new_files = []
        skipped = 0
        for file_path, info in folder_files.items():
            if file_path in itunes_files:
                continue
            if self.get_file_date_added(file_path) >= cutoff_date:
                if skip_today_added and self.was_file_added_today(file_path):
                    skipped += 1
                    continue
                if file_path not in self.load_tracking_db().get('processed_files', {}):
                    new_files.append({
                        'path': file_path, 'name': info['name'], 'size': info['size'],
                        'date_added': self.get_file_date_added(file_path),
                        'watch_folder': info.get('watch_folder', 'Unknown')
                    })
        return new_files, skipped

    def mark_files_as_processed(self, file_paths):
        tracking_db = self.load_tracking_db()
        if 'processed_files' not in tracking_db:
            tracking_db['processed_files'] = {}
        today_str = datetime.now().date().isoformat()
        for file_path in file_paths:
            tracking_db['processed_files'][file_path] = {'processed_date': today_str, 'status': 'added'} 
        self.save_tracking_db(tracking_db)

    def track_added_file(self, file_path):
        tracking_db = self.load_tracking_db()
        if 'added_files' not in tracking_db:
            tracking_db['added_files'] = {}
        tracking_db['added_files'][file_path] = datetime.now().date().isoformat()
        self.save_tracking_db(tracking_db)

    def get_today_stats(self):
        tracking_db = self.load_tracking_db()
        today_str = datetime.now().date().isoformat()
        count = 0
        for info in tracking_db.get('processed_files', {}).values():
            if info.get('processed_date') == today_str:
                count += 1
        return count

class WatchFolderManager:
    def __init__(self):
        self.watch_folders = []
        self.config_file = "watch_folders.json"
        self.load_watch_folders()

    def load_watch_folders(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    self.watch_folders = data.get('watch_folders', [])
            except:
                self.watch_folders = []

    def save_watch_folders(self):
        try:
            with open(self.config_file, 'w') as f:
                json.dump({'watch_folders': self.watch_folders}, f, indent=2)
        except:
            pass

    def add_watch_folder(self, folder):
        if folder and folder not in self.watch_folders:
            self.watch_folders.append(folder)
            self.save_watch_folders()
            return True
        return False

    def remove_watch_folder(self, folder):
        if folder in self.watch_folders:
            self.watch_folders.remove(folder)
            self.save_watch_folders()
            return True
        return False

    def get_watch_folders(self):
        return self.watch_folders.copy()

    def count_files_in_folder(self, folder_path):
        """Quick count of music files in a folder"""
        music_extensions = {'.mp3', '.m4a', '.wav', '.aac', '.flac', '.alac', '.mp4', '.ogg'}
        count = 0
        try:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in music_extensions):
                        count += 1
                        if count > 1000:
                            return "1000+"
        except:
            return "Error"
        return str(count) if count < 1000 else "1000+"

    def scan_all_folders(self, status_callback=None):
        all_files = {}
        music_extensions = {'.mp3', '.m4a', '.wav', '.aac', '.flac', '.alac', '.mp4', '.ogg'}
        total = 0
        
        for folder in self.watch_folders:
            if not os.path.exists(folder):
                if status_callback:
                    status_callback(f"⚠️ Missing: {folder}")
                continue
            if status_callback:
                status_callback(f"🔍 Scanning: {os.path.basename(folder)}")
            count = 0
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if any(file.lower().endswith(ext) for ext in music_extensions):
                        path = os.path.join(root, file)
                        try:
                            stat = os.stat(path)
                            all_files[path] = {
                                'name': file, 'size': stat.st_size / (1024 * 1024),
                                'path': path, 'watch_folder': folder
                            }
                            count += 1
                            total += 1
                            if status_callback and count % 200 == 0:
                                status_callback(f"📁 {os.path.basename(folder)}: {count} files")
                        except:
                            continue
            if status_callback:
                status_callback(f"✅ {os.path.basename(folder)}: {count} files")
        return all_files, total

class iTunesLibraryManager:
    def __init__(self, root):
        self.root = root
        self.root.title("iTunes Library Manager")
        self.root.geometry("1920x1080")
        ModernTheme.apply_theme(root)
        
        self.itunes_xml_path = None
        self.watch_folder_manager = WatchFolderManager()
        self.library_tracks = {}
        self.folder_files = {}
        self.new_files = []
        self.scanning = False
        self.skipped_today = 0
        
        self.date_tracker = DateTrackedLibraryManager()
        self.backup_manager = iTunesBackupManager()
        self.lookback_days = 0
        self.auto_backup = tk.BooleanVar(value=True)
        self.skip_today = tk.BooleanVar(value=True)
        
        self.setup_ui()
        self.load_config()
        
        self.root.bind('<F5>', lambda e: self.scan_changes())
        self.root.bind('<Control-n>', lambda e: self.add_all_new())
        
    def setup_ui(self):
        # Main container using grid with proper weights
        main = ttk.Frame(self.root, padding="10")
        main.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights - this is crucial for proper expansion
        main.columnconfigure(0, weight=1)
        main.rowconfigure(5, weight=1)  # Give weight to the row containing the notebook
        
        # Row 0: Header
        self.create_header(main)
        
        # Row 1: Path Configuration
        self.create_path_frame(main)
        
        # Row 2: Watch Folders
        self.create_watch_folders_frame(main)
        
        # Row 3: Settings row (duplicate prevention, backup, date filter)
        self.create_settings_row(main)
        
        # Row 4: Action buttons
        self.create_action_buttons(main)
        
        # Row 5: Main notebook with tabs (this will expand)
        self.create_main_notebook(main)
        
        # Row 6: Status bar
        self.create_status_bar(main)
        
    def create_header(self, parent):
        header_frame = ttk.Frame(parent)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        header_frame.columnconfigure(1, weight=1)
        
        title_font = ('Segoe UI', 18, 'bold')
        title_label = tk.Label(header_frame, text="💿 iTunes Library Manager", 
                              font=title_font, bg=ModernTheme.BG_DARK, 
                              fg=ModernTheme.ACCENT_BLUE)
        title_label.grid(row=0, column=0, sticky=tk.W)
        
        stats_frame = ttk.Frame(header_frame)
        stats_frame.grid(row=0, column=1, sticky=tk.E)
        
        self.track_count_label = ttk.Label(stats_frame, text="📊 Library: Not loaded", font=('Segoe UI', 10))
        self.track_count_label.pack(side=tk.LEFT, padx=(0, 15))
        
        self.folder_count_label = ttk.Label(stats_frame, text="📁 Watch folders: 0 folders", font=('Segoe UI', 10))
        self.folder_count_label.pack(side=tk.LEFT)
        
    def create_path_frame(self, parent):
        path_frame = ttk.LabelFrame(parent, text="📂 Path Configuration", padding="10")
        path_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        path_frame.columnconfigure(1, weight=1)
        
        ttk.Label(path_frame, text="iTunes Library.xml:").grid(row=0, column=0, padx=(0, 10))
        self.itunes_var = tk.StringVar()
        self.itunes_entry = ttk.Entry(path_frame, textvariable=self.itunes_var)
        self.itunes_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(path_frame, text="Browse", command=self.browse_itunes, style="Accent.TButton").grid(row=0, column=2)
        
    def create_watch_folders_frame(self, parent):
        watch_frame = ttk.LabelFrame(parent, text="📁 Watch Folders", padding="10")
        watch_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        watch_frame.columnconfigure(0, weight=1)
        
        # Tree frame with scrollbar
        tree_frame = ttk.Frame(watch_frame)
        tree_frame.grid(row=0, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 5))
        tree_frame.columnconfigure(0, weight=1)
        
        columns = ("Status", "Files")
        self.watch_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", height=4)
        self.watch_tree.heading("#0", text="Folder")
        self.watch_tree.heading("Status", text="Status")
        self.watch_tree.heading("Files", text="Files")
        self.watch_tree.column("#0", width=500)
        self.watch_tree.column("Status", width=80)
        self.watch_tree.column("Files", width=100)
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.watch_tree.yview)
        self.watch_tree.configure(yscrollcommand=vsb.set)
        self.watch_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        btn_frame = ttk.Frame(watch_frame)
        btn_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(5, 0))
        ttk.Button(btn_frame, text="➕ Add Folder", command=self.add_watch_folder, style="Accent.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="❌ Remove", command=self.remove_watch_folder, style="Danger.TButton").pack(side=tk.LEFT)
        
        self.refresh_watch_list()
        
    def create_settings_row(self, parent):
        settings_frame = ttk.Frame(parent)
        settings_frame.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        settings_frame.columnconfigure(3, weight=1)
        
        # Duplicate prevention
        ttk.Checkbutton(settings_frame, text="🛡️ Skip duplicates (today)", variable=self.skip_today).pack(side=tk.LEFT, padx=(0, 15))
        
        # Auto backup
        ttk.Checkbutton(settings_frame, text="💾 Auto-backup", variable=self.auto_backup).pack(side=tk.LEFT, padx=(0, 15))
        
        # Date filter
        ttk.Label(settings_frame, text="Show:").pack(side=tk.LEFT, padx=(10, 5))
        self.days_var = tk.StringVar(value="Today")
        days_combo = ttk.Combobox(settings_frame, textvariable=self.days_var, 
                                  values=["Today", "1 day", "3 days", "7 days", "14 days", "30 days", "All"],
                                  width=12, state="readonly")
        days_combo.pack(side=tk.LEFT)
        days_combo.bind('<<ComboboxSelected>>', self.on_days_changed)
        
        # Buttons on the right
        ttk.Button(settings_frame, text="📊 Stats", command=self.show_stats, style="Accent.TButton").pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(settings_frame, text="💾 Backup Now", command=lambda: self.create_backup("manual"), style="Success.TButton").pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(settings_frame, text="🔄 Reset DB", command=self.reset_tracking, style="Warning.TButton").pack(side=tk.RIGHT)
        
    def create_action_buttons(self, parent):
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.scan_btn = ttk.Button(button_frame, text="🔍 Scan for New Files", command=self.scan_changes, style="Accent.TButton")
        self.scan_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.add_all_btn = ttk.Button(button_frame, text="✨ Add All New", command=self.add_all_new, style="Success.TButton")
        self.add_all_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.add_selected_btn = ttk.Button(button_frame, text="➕ Add Selected", command=self.add_selected, style="Success.TButton")
        self.add_selected_btn.pack(side=tk.LEFT)
        
    def create_main_notebook(self, parent):
        # Create notebook - this will expand to fill available space
        self.notebook = ttk.Notebook(parent)
        self.notebook.grid(row=5, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # New Files Tab
        new_files_frame = ttk.Frame(self.notebook)
        self.notebook.add(new_files_frame, text="✨ New Files")
        self.create_files_tab(new_files_frame)
        
        # Library Browser Tab
        library_frame = ttk.Frame(self.notebook)
        self.notebook.add(library_frame, text="📚 Library Browser")
        self.create_library_tab(library_frame)
        
        # Backup Manager Tab
        backup_frame = ttk.Frame(self.notebook)
        self.notebook.add(backup_frame, text="💾 Backups")
        self.create_backup_tab(backup_frame)
        
    def create_files_tab(self, parent):
        # Main tree frame
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)
        
        columns = ("Path", "Size", "Date Added", "Watch Folder")
        self.files_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings")
        self.files_tree.heading("#0", text="Track Name")
        self.files_tree.heading("Path", text="Path")
        self.files_tree.heading("Size", text="Size (MB)")
        self.files_tree.heading("Date Added", text="Date Added")
        self.files_tree.heading("Watch Folder", text="Watch Folder")
        
        self.files_tree.column("#0", width=300)
        self.files_tree.column("Path", width=500)
        self.files_tree.column("Size", width=80, anchor=tk.CENTER)
        self.files_tree.column("Date Added", width=100, anchor=tk.CENTER)
        self.files_tree.column("Watch Folder", width=200)
        
        # Scrollbars
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.files_tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.files_tree.xview)
        self.files_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.files_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Selection info
        info_frame = ttk.Frame(parent)
        info_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        self.selection_label = ttk.Label(info_frame, text="0 files selected")
        self.selection_label.pack(side=tk.LEFT)
        
        ttk.Button(info_frame, text="Select All", command=self.select_all).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(info_frame, text="Clear", command=self.clear_selection).pack(side=tk.RIGHT)
        
        self.files_tree.bind('<<TreeviewSelect>>', self.on_select)
        
    def create_library_tab(self, parent):
        # Search frame
        search_frame = ttk.Frame(parent)
        search_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(search_frame, text="🔍 Search:").pack(side=tk.LEFT, padx=(0, 10))
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.filter_library())
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=40)
        search_entry.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(search_frame, text="Filter:").pack(side=tk.LEFT, padx=(10, 5))
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(search_frame, textvariable=self.filter_var, 
                                   values=["All", "Artist", "Album", "Genre"], width=12)
        filter_combo.pack(side=tk.LEFT)
        filter_combo.bind('<<ComboboxSelected>>', lambda e: self.filter_library())
        
        # Tree frame
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        tree_frame.columnconfigure(0, weight=1)
        tree_frame.rowconfigure(0, weight=1)
        
        columns = ("Artist", "Album", "Genre", "Year", "Location")
        self.library_tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings")
        self.library_tree.heading("#0", text="Track Name")
        self.library_tree.heading("Artist", text="Artist")
        self.library_tree.heading("Album", text="Album")
        self.library_tree.heading("Genre", text="Genre")
        self.library_tree.heading("Year", text="Year")
        self.library_tree.heading("Location", text="Location")
        
        self.library_tree.column("#0", width=300)
        self.library_tree.column("Artist", width=150)
        self.library_tree.column("Album", width=200)
        self.library_tree.column("Genre", width=100)
        self.library_tree.column("Year", width=60, anchor=tk.CENTER)
        self.library_tree.column("Location", width=400)
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.library_tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.library_tree.xview)
        self.library_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.library_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
    def create_backup_tab(self, parent):
        # Controls
        controls_frame = ttk.Frame(parent)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(controls_frame, text="Backup Location:").pack(side=tk.LEFT, padx=(0, 10))
        self.backup_path_var = tk.StringVar(value="A:\\Backups\\iTunes_Backups")
        backup_entry = ttk.Entry(controls_frame, textvariable=self.backup_path_var, width=50, state='readonly')
        backup_entry.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Change", command=self.change_backup_location).pack(side=tk.LEFT)
        
        # Stats
        stats_frame = ttk.LabelFrame(parent, text="Statistics", padding="10")
        stats_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        self.backup_stats_label = ttk.Label(stats_frame, text="Loading...")
        self.backup_stats_label.pack()
        
        # Backup list
        list_frame = ttk.LabelFrame(parent, text="Backup History", padding="10")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        columns = ("Date", "Size", "Reason", "Location")
        self.backup_tree = ttk.Treeview(list_frame, columns=columns, show="tree headings", height=15)
        self.backup_tree.heading("#0", text="Backup File")
        self.backup_tree.heading("Date", text="Date")
        self.backup_tree.heading("Size", text="Size (MB)")
        self.backup_tree.heading("Reason", text="Reason")
        self.backup_tree.heading("Location", text="Path")
        
        self.backup_tree.column("#0", width=250)
        self.backup_tree.column("Date", width=150)
        self.backup_tree.column("Size", width=80, anchor=tk.CENTER)
        self.backup_tree.column("Reason", width=100)
        self.backup_tree.column("Location", width=400)
        
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=self.backup_tree.yview)
        hsb = ttk.Scrollbar(list_frame, orient="horizontal", command=self.backup_tree.xview)
        self.backup_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.backup_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        vsb.grid(row=0, column=1, sticky=(tk.N, tk.S))
        hsb.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # Action buttons
        action_frame = ttk.Frame(parent)
        action_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        ttk.Button(action_frame, text="Create Backup", command=lambda: self.create_backup("manual"), style="Success.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(action_frame, text="Restore Selected", command=self.restore_selected_backup, style="Warning.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(action_frame, text="Delete Selected", command=self.delete_selected_backup, style="Danger.TButton").pack(side=tk.LEFT)
        
        self.refresh_backup_list()
        
    def create_status_bar(self, parent):
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        status_frame.columnconfigure(0, weight=1)
        
        self.status_var = tk.StringVar(value="✅ Ready")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, relief=tk.SUNKEN)
        status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate', length=150)
        self.progress.pack(side=tk.RIGHT)
        
    # Core functionality methods
    def browse_itunes(self):
        filename = filedialog.askopenfilename(
            title="Select iTunes Library.xml",
            filetypes=[("XML files", "*.xml"), ("All files", "*.*")]
        )
        if filename:
            self.itunes_var.set(filename)
            self.itunes_xml_path = filename
            self.status_var.set(f"📚 Loading library from: {os.path.basename(filename)}")
            self.load_library()

    def load_config(self):
        config_file = "itunes_manager_config.json"
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    if 'itunes_xml' in config and os.path.exists(config['itunes_xml']):
                        self.itunes_var.set(config['itunes_xml'])
                        self.itunes_xml_path = config['itunes_xml']
                        self.load_library()
                    if 'lookback_days' in config:
                        day_map = {0: "Today", 1: "1 day", 3: "3 days", 7: "7 days", 14: "14 days", 30: "30 days", None: "All"}
                        self.days_var.set(day_map.get(config['lookback_days'], "Today"))
                    if 'auto_backup' in config:
                        self.auto_backup.set(config['auto_backup'])
                    if 'skip_today' in config:
                        self.skip_today.set(config['skip_today'])
            except:
                pass

    def save_config(self):
        day_map = {"Today": 0, "1 day": 1, "3 days": 3, "7 days": 7, "14 days": 14, "30 days": 30, "All": None}
        config = {
            'itunes_xml': self.itunes_var.get(),
            'lookback_days': day_map.get(self.days_var.get(), 0),
            'auto_backup': self.auto_backup.get(),
            'skip_today': self.skip_today.get()
        }
        with open("itunes_manager_config.json", 'w') as f:
            json.dump(config, f)

    def load_library(self):
        if not self.itunes_xml_path or not os.path.exists(self.itunes_xml_path):
            self.status_var.set("❌ iTunes library file not found")
            self.track_count_label.config(text="📊 Library: Not loaded")
            return False
        
        try:
            self.status_var.set("📚 Loading iTunes library...")
            self.start_progress()
            self.root.update()
            
            # Parse XML
            tree = ET.parse(self.itunes_xml_path)
            root = tree.getroot()
            
            # Find the Tracks dictionary
            tracks_dict = None
            for child in root:
                if child.tag == 'dict':
                    children_list = list(child)
                    for i, elem in enumerate(children_list):
                        if elem.tag == 'key' and elem.text == 'Tracks':
                            if i + 1 < len(children_list):
                                tracks_dict = children_list[i + 1]
                            break
                    if tracks_dict is not None:
                        break
            
            if tracks_dict is None:
                self.status_var.set("❌ Could not find Tracks in iTunes XML")
                self.track_count_label.config(text="📊 Library: Not loaded")
                self.stop_progress()
                return False
            
            # Parse tracks
            self.library_tracks = {}
            current_track = {}
            
            def parse_dict(dict_elem):
                track_data = {}
                children = list(dict_elem)
                for i in range(0, len(children) - 1, 2):
                    if i + 1 < len(children):
                        key_elem = children[i]
                        value_elem = children[i + 1]
                        if key_elem.tag == 'key':
                            key = key_elem.text
                            if value_elem.tag == 'string':
                                track_data[key] = value_elem.text
                            elif value_elem.tag == 'integer':
                                track_data[key] = value_elem.text
                            elif value_elem.tag == 'true':
                                track_data[key] = True
                            elif value_elem.tag == 'false':
                                track_data[key] = False
                return track_data
            
            # Iterate through tracks
            for child in tracks_dict:
                if child.tag == 'key':
                    if current_track and 'Track ID' in current_track:
                        track_id = current_track['Track ID']
                        self.library_tracks[track_id] = current_track
                    current_track = {'Track ID': child.text}
                elif child.tag == 'dict':
                    track_data = parse_dict(child)
                    current_track.update(track_data)
            
            # Add the last track
            if current_track and 'Track ID' in current_track:
                self.library_tracks[current_track['Track ID']] = current_track
            
            track_count = len(self.library_tracks)
            self.track_count_label.config(text=f"📊 Library: {track_count:,} tracks")
            self.status_var.set(f"✅ Loaded {track_count:,} tracks from iTunes library")
            
            # Update library browser
            self.update_library_display()
            
            self.stop_progress()
            return True
            
        except Exception as e:
            self.status_var.set(f"❌ Error loading library: {str(e)[:80]}")
            self.track_count_label.config(text="📊 Library: Error loading")
            self.stop_progress()
            return False

    def update_library_display(self):
        for item in self.library_tree.get_children():
            self.library_tree.delete(item)
        
        count = 0
        for track in list(self.library_tracks.values())[:2000]:
            name = track.get('Name', 'Unknown')
            artist = track.get('Artist', 'Unknown')
            album = track.get('Album', 'Unknown')
            genre = track.get('Genre', 'Unknown')
            year = track.get('Year', '')
            location = track.get('Location', '')[:80] if track.get('Location') else ''
            
            # Clean up location URL
            if location.startswith('file://localhost/'):
                location = location[16:]
            elif location.startswith('file://'):
                location = location[7:]
            from urllib.parse import unquote
            location = unquote(location)[:80]
            
            self.library_tree.insert("", "end", text=name, values=(artist, album, genre, year, location))
            count += 1
        
        if len(self.library_tracks) > 2000:
            self.library_tree.insert("", "end", text=f"... and {len(self.library_tracks) - 2000} more tracks", values=(" ", " ", " ", " ", " "))

    def filter_library(self):
        search = self.search_var.get().lower()
        filter_by = self.filter_var.get()
        
        for item in self.library_tree.get_children():
            self.library_tree.delete(item)
        
        if not search:
            self.update_library_display()
            return
        
        count = 0
        for track in self.library_tracks.values():
            name = track.get('Name', '').lower()
            artist = track.get('Artist', '').lower()
            album = track.get('Album', '').lower()
            genre = track.get('Genre', '').lower()
            
            match = False
            if filter_by == "All":
                if search in name or search in artist or search in album or search in genre:
                    match = True
            elif filter_by == "Artist" and search in artist:
                match = True
            elif filter_by == "Album" and search in album:
                match = True
            elif filter_by == "Genre" and search in genre:
                match = True
            
            if match and count < 2000:
                location = track.get('Location', '')[:80] if track.get('Location') else ''
                if location.startswith('file://localhost/'):
                    location = location[16:]
                elif location.startswith('file://'):
                    location = location[7:]
                from urllib.parse import unquote
                location = unquote(location)[:80]
                
                self.library_tree.insert("", "end", text=track.get('Name', 'Unknown'), 
                                        values=(track.get('Artist', 'Unknown'), track.get('Album', 'Unknown'),
                                                track.get('Genre', 'Unknown'), track.get('Year', ''), location))
                count += 1
        
        self.status_var.set(f"🔍 Found {count} matching tracks")

    def refresh_watch_list(self):
        for item in self.watch_tree.get_children():
            self.watch_tree.delete(item)
        
        folders = self.watch_folder_manager.get_watch_folders()
        for folder in folders:
            if os.path.exists(folder):
                status = "✅ Exists"
                file_count = self.watch_folder_manager.count_files_in_folder(folder)
            else:
                status = "❌ Missing"
                file_count = "N/A"
            
            self.watch_tree.insert("", "end", text=folder, values=(status, file_count))
        
        # Update folder count label
        self.folder_count_label.config(text=f"📁 Watch folders: {len(folders)} folders")

    def add_watch_folder(self):
        folder = filedialog.askdirectory(title="Select Watch Folder")
        if folder:
            if self.watch_folder_manager.add_watch_folder(folder):
                self.refresh_watch_list()
                self.status_var.set(f"✅ Added watch folder: {folder}")
                messagebox.showinfo("Success", f"Added watch folder:\n{folder}")
            else:
                messagebox.showwarning("Already Exists", f"This folder is already in the watch list:\n{folder}")

    def remove_watch_folder(self):
        selected = self.watch_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select a watch folder to remove")
            return
        
        item = self.watch_tree.item(selected[0])
        folder_path = item['text']
        
        if messagebox.askyesno("Confirm Remove", f"Remove watch folder:\n\n{folder_path}\n\nThis will stop monitoring this folder."):
            self.watch_folder_manager.remove_watch_folder(folder_path)
            self.refresh_watch_list()
            self.status_var.set(f"✅ Removed watch folder: {folder_path}")

    def scan_watch_folders(self):
        folders = self.watch_folder_manager.get_watch_folders()
        if not folders:
            self.status_var.set("❌ No watch folders configured")
            messagebox.showwarning("No Folders", "Please add watch folders first")
            return False
        
        self.folder_files, total = self.watch_folder_manager.scan_all_folders(
            lambda msg: self.root.after(0, lambda: self.status_var.set(msg))
        )
        
        # Update folder count label with file count
        folder_count = len(folders)
        self.folder_count_label.config(text=f"📁 Watch folders: {folder_count} folders, {total:,} files")
        self.status_var.set(f"✅ Found {total:,} music files across {folder_count} watch folders")
        
        # Update watch list with file counts
        self.refresh_watch_list()
        
        return True

    def scan_changes(self):
        if self.scanning:
            return
        
        if not self.watch_folder_manager.get_watch_folders():
            messagebox.showwarning("No Folders", "Please add watch folders first")
            return
        
        if not self.itunes_xml_path:
            messagebox.showwarning("No Library", "Please select iTunes Library.xml first")
            return
        
        if self.auto_backup.get() and self.itunes_xml_path:
            self.create_backup("pre_scan")
        
        self.scanning = True
        self.scan_btn.config(state='disabled', text="⏳ Scanning...")
        self.start_progress()
        
        def scan():
            try:
                if self.load_library():
                    if self.scan_watch_folders():
                        self.find_new_files()
            except Exception as e:
                self.root.after(0, lambda: self.status_var.set(f"❌ Scan error: {str(e)[:50]}"))
            finally:
                self.root.after(0, self.scan_done)
        
        threading.Thread(target=scan, daemon=True).start()

    def find_new_files(self):
        day_map = {"Today": 0, "1 day": 1, "3 days": 3, "7 days": 7, "14 days": 14, "30 days": 30, "All": None}
        lookback = day_map.get(self.days_var.get(), 0)
        
        # FIX 3: Pass 'lookback' directly instead of forcing it to None when it's 0
        self.new_files, self.skipped_today = self.date_tracker.filter_new_files_by_date(
            self.folder_files, self.library_tracks, lookback,
            self.skip_today.get()
        )
        self.update_files_display()
        msg = f"✅ Found {len(self.new_files)} new files"
        if self.skipped_today > 0:
            msg += f" (skipped {self.skipped_today} duplicates)"
        self.status_var.set(msg)
        
        # Update tab title with count
        self.notebook.tab(0, text=f"✨ New Files ({len(self.new_files)})")

    def update_files_display(self):
        for item in self.files_tree.get_children():
            self.files_tree.delete(item)
        
        for f in self.new_files:
            tags = ('today',) if f['date_added'] == datetime.now().date() else ()
            self.files_tree.insert("", "end", text=f['name'], 
                                  values=(f['path'], f"{f['size']:.2f}", f['date_added'].isoformat(), f['watch_folder']),
                                  tags=tags)
        
        self.files_tree.tag_configure('today', background=ModernTheme.ACCENT_GREEN, foreground='white')
        self.on_select()

    def scan_done(self):
        self.scanning = False
        self.scan_btn.config(state='normal', text="🔍 Scan for New Files")
        self.stop_progress()

    def on_days_changed(self, event=None):
        if self.folder_files:
            self.find_new_files()
        self.save_config()

    def show_stats(self):
        today_added = self.date_tracker.get_today_stats()
        messagebox.showinfo("Statistics", 
            f"📊 Activity Summary\n\n"
            f"✅ Files added today: {today_added}\n"
            f"📁 New files found: {len(self.new_files)}\n"
            f"🛡️ Duplicates skipped: {self.skipped_today}\n\n"
            f"📂 Watch folders: {len(self.watch_folder_manager.get_watch_folders())}\n"
            f"🎵 Library tracks: {len(self.library_tracks):,}")

    def reset_tracking(self):
        if messagebox.askyesno("Reset Tracking", 
                               "Reset tracking database?\n\nThis will forget which files were added today and may show duplicates again!",
                              icon='warning'):
            if os.path.exists("tracking_database.json"):
                os.remove("tracking_database.json")
            self.date_tracker = DateTrackedLibraryManager()
            self.status_var.set("✅ Tracking database reset")
            if self.folder_files:
                self.find_new_files()

    def create_backup(self, reason="manual"):
        if not self.itunes_xml_path or not os.path.exists(self.itunes_xml_path):
            messagebox.showwarning("No Library", "Please select iTunes Library.xml first")
            return
        
        self.status_var.set("📦 Creating backup...")
        self.start_progress()
        
        def backup():
            path = self.backup_manager.create_backup(self.itunes_xml_path, reason)
            self.root.after(0, lambda: self.backup_done(path))
        
        threading.Thread(target=backup, daemon=True).start()

    def backup_done(self, path):
        self.stop_progress()
        if path:
            self.status_var.set(f"✅ Backup created: {os.path.basename(path)}")
            self.refresh_backup_list()
        else:
            self.status_var.set("❌ Backup failed")

    def refresh_backup_list(self):
        for item in self.backup_tree.get_children():
            self.backup_tree.delete(item)
        
        for backup in self.backup_manager.get_backups():
            size_mb = backup.size / (1024 * 1024)
            self.backup_tree.insert("", "end", text=backup.filename, 
                                  values=(backup.date.strftime("%Y-%m-%d %H:%M:%S"), 
                                         f"{size_mb:.2f}", backup.reason, backup.path))
        
        stats = self.backup_manager.get_backup_stats()
        if stats['total_backups'] > 0:
            self.backup_stats_label.config(
                text=f"📊 Total: {stats['total_backups']} backups | Size: {stats['total_size_mb']:.2f} MB | "
                     f"Oldest: {stats['oldest'].strftime('%Y-%m-%d') if stats['oldest'] else 'N/A'}")
        else:
            self.backup_stats_label.config(text="No backups found")

    def restore_selected_backup(self):
        selected = self.backup_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select a backup to restore")
            return
        
        item = self.backup_tree.item(selected[0])
        backup_filename = item['text']
        backup_path = item['values'][3]
        
        if messagebox.askyesno("Restore Backup", 
                              f"Restore {backup_filename}?\n\nThis will overwrite your current iTunes library file!\n\nMake sure iTunes is closed.",
                              icon='warning'):
            self.create_backup("pre_restore")
            if self.backup_manager.restore_backup(backup_path, self.itunes_xml_path):
                self.status_var.set("✅ Backup restored successfully")
                messagebox.showinfo("Success", "Backup restored!\n\nPlease restart iTunes to see the changes.")
                self.load_library()
            else:
                self.status_var.set("❌ Restore failed")
                messagebox.showerror("Error", "Failed to restore backup")

    def delete_selected_backup(self):
        selected = self.backup_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select a backup to delete")
            return
        
        item = self.backup_tree.item(selected[0])
        backup_filename = item['text']
        backup_path = item['values'][3]
        
        if messagebox.askyesno("Delete Backup", f"Delete {backup_filename}?\n\nThis action cannot be undone."):
            try:
                if os.path.exists(backup_path):
                    os.remove(backup_path)
                
                metadata = self.backup_manager.load_backup_metadata()
                metadata['backups'] = [b for b in metadata['backups'] if b['path'] != backup_path]
                with open(self.backup_manager.backup_metadata_file, 'w') as f:
                    json.dump(metadata, f, indent=2)
                
                self.refresh_backup_list()
                self.status_var.set("✅ Backup deleted")
            except Exception as e:
                self.status_var.set(f"❌ Delete failed: {str(e)[:50]}")
                messagebox.showerror("Error", f"Failed to delete backup:\n{str(e)}")

    def change_backup_location(self):
        new_loc = filedialog.askdirectory(title="Select Backup Folder", initialdir="A:\\")
        if new_loc:
            self.backup_manager = iTunesBackupManager(backup_root=new_loc)
            self.backup_path_var.set(os.path.join(new_loc, "iTunes_Backups"))
            self.refresh_backup_list()
            self.status_var.set(f"✅ Backup location changed to: {new_loc}")

    def add_to_itunes(self, files):
        if not files:
            return
        
        if self.skip_today.get():
            already = [os.path.basename(f) for f in files if self.date_tracker.was_file_added_today(f)]
            if already:
                result = messagebox.askyesno("Duplicate Warning", 
                    f"The following {len(already)} file(s) were already added today:\n\n"
                    f"{chr(10).join(already[:5])}\n\n"
                    f"Adding them again may create duplicates.\n\nContinue?",
                    icon='warning')
                if not result:
                    return
        
        if not messagebox.askyesno("Confirm Add", f"Add {len(files)} track(s) to iTunes library?\n\nFiles will be added as references (not copied).\n\nMake sure iTunes is running."):
            return
        
        try:
            import win32com.client
            self.status_var.set(f"🎵 Adding {len(files)} tracks to iTunes...")
            self.start_progress()
            self.root.update()
            
            itunes = win32com.client.Dispatch("iTunes.Application")
            library = itunes.LibraryPlaylist
            
            added = 0
            failed = []
            skipped = 0
            
            for i, path in enumerate(files):
                if os.path.exists(path):
                    if self.skip_today.get() and self.date_tracker.was_file_added_today(path):
                        skipped += 1
                        continue
                    
                    try:
                        library.AddFile(path)
                        added += 1
                        self.date_tracker.track_added_file(path)
                        self.status_var.set(f"✅ Added {i+1}/{len(files)}: {os.path.basename(path)}")
                        self.root.update()
                    except Exception as e:
                        failed.append(os.path.basename(path))
            
            self.date_tracker.mark_files_as_processed([p for p in files if os.path.exists(p)])
            self.stop_progress()
            
            if added > 0:
                msg = f"✅ Added {added} tracks to iTunes"
                if skipped > 0:
                    msg += f"\n(Skipped {skipped} duplicates)"
                if failed:
                    msg += f"\nFailed: {', '.join(failed)}"
                
                self.status_var.set(f"✅ Added {added} tracks")
                messagebox.showinfo("Success", msg)
                
                if self.auto_backup.get():
                    self.create_backup("after_add")
                
                self.load_library()
                self.find_new_files()
            else:
                if skipped > 0:
                    self.status_var.set("ℹ️ All files were already added today")
                    messagebox.showinfo("No New Files", f"All {skipped} selected file(s) were already added today.")
                else:
                    self.status_var.set("❌ Failed to add tracks")
                    messagebox.showerror("Error", "Failed to add tracks to iTunes.\n\nMake sure iTunes is running.")
        
        except ImportError:
            self.stop_progress()
            messagebox.showerror("Missing Dependency", 
                                "pywin32 is required for iTunes integration.\n\n"
                                "Please install it using:\npip install pywin32")
        except Exception as e:
            self.stop_progress()
            messagebox.showerror("Error", f"Failed to add tracks:\n{str(e)}")

    def add_selected(self):
        selected = self.files_tree.selection()
        if not selected:
            messagebox.showinfo("No Selection", "Please select tracks to add")
            return
        
        files = [self.files_tree.item(item)['values'][0] for item in selected]
        self.add_to_itunes(files)

    def add_all_new(self):
        if not self.new_files:
            messagebox.showinfo("No Files", "No new files found to add.\n\nClick 'Scan for New Files' first.")
            return
        
        self.add_to_itunes([f['path'] for f in self.new_files])

    def select_all(self):
        for item in self.files_tree.get_children():
            self.files_tree.selection_add(item)
        self.on_select()

    def clear_selection(self):
        self.files_tree.selection_remove(*self.files_tree.selection())
        self.on_select()

    def on_select(self, event=None):
        count = len(self.files_tree.selection())
        self.selection_label.config(text=f"{count} file(s) selected")

    def start_progress(self):
        self.progress.start(10)

    def stop_progress(self):
        self.progress.stop()

def main():
    root = tk.Tk()
    root.minsize(1200, 700)
    # Center on screen
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    x = (screen_width - 1920) // 2
    y = (screen_height - 1080) // 2
    root.geometry(f'1920x1080+{x}+{y}')

    app = iTunesLibraryManager(root)
    root.mainloop()

if __name__ == "__main__":
    main()