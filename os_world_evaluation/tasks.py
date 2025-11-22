TASKS = [
    # Web Apps Category
    {
        "id": "open_browser_search",
        "category": "web_apps", 
        "instruction": "Open Firefox browser and search for 'weather forecast'",
        "evaluator": {
            "func": "check_include_exclude",
            "result": {"type": "vm_command_line", "command": "ps aux | grep firefox"},
            "expected": {"type": "rule", "rules": {"include": ["firefox"], "exclude": ["grep"]}}
        }
    },
    {
        "id": "bookmark_website",
        "category": "web_apps",
        "instruction": "Bookmark the current webpage in Firefox",
        "evaluator": {
            "func": "check_file_exists",
            "result": {"type": "vm_file_path", "path": "~/.mozilla/firefox/*/places.sqlite"},
            "expected": {"type": "rule", "rules": {"exists": True}}
        }
    },
    
    # File Operations Category  
    {
        "id": "create_text_file",
        "category": "file_ops",
        "instruction": "Create a new text file named 'notes.txt' on the desktop with content 'Hello World'",
        "evaluator": {
            "func": "check_file_content",
            "result": {"type": "vm_file_path", "path": "~/Desktop/notes.txt"},
            "expected": {"type": "rule", "rules": {"content_include": ["Hello World"]}}
        }
    },
    {
        "id": "organize_files",
        "category": "file_ops", 
        "instruction": "Create a folder called 'Documents' on desktop and move all text files into it",
        "evaluator": {
            "func": "check_directory_structure",
            "result": {"type": "vm_directory", "path": "~/Desktop"},
            "expected": {"type": "rule", "rules": {"has_directory": "Documents", "files_in_dir": {"Documents": [".txt"]}}}
        }
    },
    {
        "id": "delete_file",
        "category": "file_ops",
        "instruction": "Delete the file 'temp.txt' from the desktop",
        "evaluator": {
            "func": "check_file_exists", 
            "result": {"type": "vm_file_path", "path": "~/Desktop/temp.txt"},
            "expected": {"type": "rule", "rules": {"exists": False}}
        }
    },
    
    # Desktop Utilities Category
    {
        "id": "install_spotify",
        "category": "utilities",
        "instruction": "Install Spotify using the terminal with snap",
        "evaluator": {
            "func": "check_include_exclude",
            "result": {"type": "vm_command_line", "command": "which spotify"},
            "expected": {"type": "rule", "rules": {"include": ["spotify"], "exclude": ["not found"]}}
        }
    },
    {
        "id": "change_wallpaper", 
        "category": "utilities",
        "instruction": "Change the desktop wallpaper to a different image",
        "evaluator": {
            "func": "check_gsettings",
            "result": {"type": "vm_command_line", "command": "gsettings get org.gnome.desktop.background picture-uri"},
            "expected": {"type": "rule", "rules": {"not_equals": "file:///usr/share/backgrounds/ubuntu-default-greyscale-wallpaper.png"}}
        }
    },
    {
        "id": "system_info",
        "category": "utilities",
        "instruction": "Open the system information panel and check CPU details", 
        "evaluator": {
            "func": "check_include_exclude",
            "result": {"type": "vm_command_line", "command": "ps aux | grep -i 'system'"},
            "expected": {"type": "rule", "rules": {"include": ["gnome-system-monitor"], "exclude": ["grep"]}}
        }
    },
    
    # Additional Categories
    {
        "id": "use_calculator",
        "category": "office",
        "instruction": "Open calculator and calculate 15 * 8",
        "evaluator": {
            "func": "check_include_exclude", 
            "result": {"type": "vm_command_line", "command": "ps aux | grep -i calc"},
            "expected": {"type": "rule", "rules": {"include": ["gnome-calculator"], "exclude": ["grep"]}}
        }
    },
    {
        "id": "take_screenshot",
        "category": "media",
        "instruction": "Take a screenshot of the entire desktop and save it",
        "evaluator": {
            "func": "check_file_exists",
            "result": {"type": "vm_file_path", "path": "~/Pictures/Screenshot*"},
            "expected": {"type": "rule", "rules": {"exists": True}} 
        }
    }
]