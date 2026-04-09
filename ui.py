"""UI module for LocalShare using Tkinter."""
import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from typing import Optional, List, Callable
from datetime import datetime

from config import APP_NAME, APP_VERSION, OS_TYPE
from database import Database
from discovery import DiscoveryService, DiscoveredDevice
from network import FileTransferServer, FileTransferClient


class LocalShareApp:
    """Main application window for LocalShare."""
    
    def __init__(self):
        self.db = Database()
        self.user_name: Optional[str] = None
        self.discovery: Optional[DiscoveryService] = None
        self.file_server: Optional[FileTransferServer] = None
        self.file_client = FileTransferClient()
        self.devices: List[DiscoveredDevice] = []
        self.online = False
        
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("700x550")
        self.root.minsize(600, 450)
        
        # Set icon based on OS
        if OS_TYPE == 'darwin':
            self.root.tk.call('tk', 'scaling', 2.0)  # HiDPI for Mac
        
        self._build_ui()
        
        # Check first run
        self._check_first_run()
    
    def _build_ui(self):
        """Build the user interface."""
        # Main container with padding
        self.main_frame = ttk.Frame(self.root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky="nsew")
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        self.main_frame.rowconfigure(3, weight=1)  # Devices list
        self.main_frame.rowconfigure(5, weight=1)  # Log area
        
        # Title and user info
        header_frame = ttk.Frame(self.main_frame)
        header_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        
        ttk.Label(
            header_frame, 
            text=f"{APP_NAME}", 
            font=("Helvetica", 18, "bold")
        ).pack(side=tk.LEFT)
        
        self.user_label = ttk.Label(
            header_frame, 
            text="User: Not set", 
            font=("Helvetica", 10)
        )
        self.user_label.pack(side=tk.RIGHT)
        
        # Status and Online/Offline buttons
        status_frame = ttk.LabelFrame(self.main_frame, text="Status", padding="10")
        status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        status_frame.columnconfigure(0, weight=1)
        
        self.status_label = ttk.Label(
            status_frame, 
            text="Offline - Click 'Go Online' to discover devices",
            font=("Helvetica", 10)
        )
        self.status_label.grid(row=0, column=0, sticky="w")
        
        btn_frame = ttk.Frame(status_frame)
        btn_frame.grid(row=0, column=1, sticky="e")
        
        self.online_btn = ttk.Button(
            btn_frame, 
            text="Go Online",
            command=self._toggle_online
        )
        self.online_btn.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            btn_frame,
            text="Edit Name",
            command=self._edit_name
        ).pack(side=tk.LEFT, padx=2)
        
        # Devices list
        devices_frame = ttk.LabelFrame(self.main_frame, text="Online Devices", padding="5")
        devices_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=5)
        devices_frame.columnconfigure(0, weight=1)
        devices_frame.rowconfigure(0, weight=1)
        
        # Treeview for devices
        columns = ('name', 'ip', 'type')
        self.devices_tree = ttk.Treeview(
            devices_frame, 
            columns=columns, 
            show='headings',
            height=6
        )
        self.devices_tree.heading('name', text='Device Name')
        self.devices_tree.heading('ip', text='IP Address')
        self.devices_tree.heading('type', text='OS')
        self.devices_tree.column('name', width=200)
        self.devices_tree.column('ip', width=150)
        self.devices_tree.column('type', width=100)
        
        scrollbar = ttk.Scrollbar(devices_frame, orient="vertical", command=self.devices_tree.yview)
        self.devices_tree.configure(yscrollcommand=scrollbar.set)
        
        self.devices_tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        
        # Device buttons
        device_btn_frame = ttk.Frame(devices_frame)
        device_btn_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        
        ttk.Button(
            device_btn_frame,
            text="Send File to Selected",
            command=self._send_file_to_selected
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            device_btn_frame,
            text="Refresh",
            command=self._refresh_devices
        ).pack(side=tk.LEFT, padx=2)
        
        ttk.Button(
            device_btn_frame,
            text="View History",
            command=self._show_history
        ).pack(side=tk.RIGHT, padx=2)
        
        # Log / Activity area
        log_frame = ttk.LabelFrame(self.main_frame, text="Activity Log", padding="5")
        log_frame.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 9)
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        
        # Bottom status bar
        self.statusbar = ttk.Label(
            self.main_frame, 
            text=f"Ready | OS: {OS_TYPE}",
            relief=tk.SUNKEN,
            anchor=tk.W
        )
        self.statusbar.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(5, 0))
    
    def _check_first_run(self):
        """Check if first run and ask for user name."""
        self.user_name = self.db.get_user_name()
        if not self.user_name:
            self._show_name_dialog()
        else:
            self.user_label.config(text=f"User: {self.user_name}")
            self._log(f"Welcome back, {self.user_name}!")
    
    def _show_name_dialog(self):
        """Show dialog to ask for user name."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Welcome to LocalShare")
        dialog.geometry("400x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(
            dialog,
            text="Enter your name:",
            font=("Helvetica", 12)
        ).pack(pady=20)
        
        name_var = tk.StringVar()
        entry = ttk.Entry(dialog, textvariable=name_var, font=("Helvetica", 11), width=30)
        entry.pack(pady=5)
        entry.focus()
        
        def save_name():
            name = name_var.get().strip()
            if name:
                self.user_name = name
                self.db.set_user_name(name)
                self.user_label.config(text=f"User: {self.user_name}")
                self._log(f"Name set to: {self.user_name}")
                dialog.destroy()
            else:
                messagebox.showwarning("Invalid Name", "Please enter a name.")
        
        ttk.Button(dialog, text="Save", command=save_name).pack(pady=20)
        
        # Bind Enter key
        dialog.bind('<Return>', lambda e: save_name())
        
        # Wait for dialog
        self.root.wait_window(dialog)
        
        # If still no name, exit
        if not self.user_name:
            self.root.quit()
    
    def _edit_name(self):
        """Edit user name."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Name")
        dialog.geometry("350x150")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="New name:").pack(pady=10)
        
        name_var = tk.StringVar(value=self.user_name or "")
        entry = ttk.Entry(dialog, textvariable=name_var, width=30)
        entry.pack(pady=5)
        entry.select_range(0, tk.END)
        entry.focus()
        
        def save():
            name = name_var.get().strip()
            if name:
                old_name = self.user_name
                self.user_name = name
                self.db.set_user_name(name)
                self.user_label.config(text=f"User: {self.user_name}")
                self._log(f"Name changed from '{old_name}' to '{self.user_name}'")
                
                # Restart services with new name
                if self.online:
                    self._go_offline()
                    self._go_online()
                
                dialog.destroy()
        
        ttk.Button(dialog, text="Save", command=save).pack(pady=10)
        dialog.bind('<Return>', lambda e: save())
    
    def _toggle_online(self):
        """Toggle online/offline status."""
        if self.online:
            self._go_offline()
        else:
            self._go_online()
    
    def _go_online(self):
        """Go online - start discovery and file server."""
        if not self.user_name:
            self._show_name_dialog()
            return
        
        try:
            # Start discovery
            self.discovery = DiscoveryService(
                self.user_name,
                on_device_found=self._on_device_found,
                on_device_removed=self._on_device_removed
            )
            self.discovery.start()
            
            # Start file server
            self.file_server = FileTransferServer(
                self.user_name,
                on_transfer_start=self._on_transfer_start,
                on_transfer_progress=self._on_transfer_progress,
                on_transfer_complete=self._on_transfer_complete
            )
            self.file_server.start()
            
            self.online = True
            self.status_label.config(text="Online - Discovering devices...")
            self.online_btn.config(text="Go Offline")
            self._log("Status: ONLINE - Now discoverable by other devices")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to go online: {e}")
            self._log(f"Error going online: {e}")
    
    def _go_offline(self):
        """Go offline - stop services."""
        if self.discovery:
            self.discovery.stop()
            self.discovery = None
        
        if self.file_server:
            self.file_server.stop()
            self.file_server = None
        
        self.online = False
        self.devices = []
        self._update_devices_list()
        
        self.status_label.config(text="Offline - Click 'Go Online' to discover devices")
        self.online_btn.config(text="Go Online")
        self._log("Status: OFFLINE")
    
    def _on_device_found(self, device: DiscoveredDevice):
        """Handle new device found."""
        self.root.after(0, lambda: self._add_device_to_list(device))
    
    def _on_device_removed(self, device: DiscoveredDevice):
        """Handle device removed."""
        self.root.after(0, lambda: self._remove_device_from_list(device))
    
    def _add_device_to_list(self, device: DiscoveredDevice):
        """Add device to the treeview."""
        # Check if already exists
        for i, d in enumerate(self.devices):
            if d.name == device.name:
                self.devices[i] = device
                self._update_devices_list()
                return
        
        self.devices.append(device)
        self._update_devices_list()
        
        self._log(f"Found device: {device.name} ({device.device_type}) @ {device.ip}")
        
        # Log connection
        self.db.log_connection(device.name, device.ip, 'found')
    
    def _remove_device_from_list(self, device: DiscoveredDevice):
        """Remove device from the treeview."""
        self.devices = [d for d in self.devices if d.name != device.name]
        self._update_devices_list()
        self._log(f"Device left: {device.name}")
    
    def _update_devices_list(self):
        """Update the devices treeview."""
        # Clear current
        for item in self.devices_tree.get_children():
            self.devices_tree.delete(item)
        
        # Add all devices
        for device in self.devices:
            self.devices_tree.insert('', 'end', values=(
                device.name,
                device.ip,
                device.device_type.capitalize()
            ))
    
    def _refresh_devices(self):
        """Manually refresh devices list."""
        if self.discovery:
            self.devices = self.discovery.get_online_devices()
            self._update_devices_list()
            self._log(f"Refreshed: {len(self.devices)} devices online")
        else:
            messagebox.showinfo("Offline", "Please go online first.")
    
    def _send_file_to_selected(self):
        """Send file to selected device with progress dialog."""
        selection = self.devices_tree.selection()
        if not selection:
            messagebox.showinfo("No Selection", "Please select a device first.")
            return
        
        # Get selected device
        item = self.devices_tree.item(selection[0])
        device_name = item['values'][0]
        device_ip = item['values'][1]
        
        # Find full device info
        device = None
        for d in self.devices:
            if d.name == device_name and d.ip == device_ip:
                device = d
                break
        
        if not device:
            messagebox.showerror("Error", "Device information not found.")
            return
        
        # Ask for file
        file_path = filedialog.askopenfilename(
            title=f"Select file to send to {device_name}",
            filetypes=[
                ("All Files", "*.*"),
                ("Documents", "*.pdf *.doc *.docx *.txt"),
                ("Images", "*.jpg *.jpeg *.png *.gif"),
                ("Videos", "*.mp4 *.avi *.mov"),
                ("Music", "*.mp3 *.wav *.flac")
            ]
        )
        
        if not file_path:
            return
        
        file_size = os.path.getsize(file_path)
        file_name = os.path.basename(file_path)
        size_mb = file_size / (1024 * 1024)
        
        # Confirm large file
        if size_mb > 100:
            if not messagebox.askyesno(
                "Large File",
                f"This file is {size_mb:.1f} MB.\nAre you sure you want to send it to {device_name}?"
            ):
                return
        
        # Create progress dialog
        progress_dialog = tk.Toplevel(self.root)
        progress_dialog.title(f"Sending to {device_name}")
        progress_dialog.geometry("400x150")
        progress_dialog.transient(self.root)
        progress_dialog.resizable(False, False)
        
        ttk.Label(
            progress_dialog,
            text=f"Sending: {file_name}",
            font=("Helvetica", 11, "bold")
        ).pack(pady=10)
        
        size_label = ttk.Label(
            progress_dialog,
            text=f"Size: {size_mb:.2f} MB"
        )
        size_label.pack()
        
        # Progress bar
        progress_var = tk.DoubleVar(value=0)
        progress_bar = ttk.Progressbar(
            progress_dialog,
            variable=progress_var,
            maximum=100,
            length=350,
            mode='determinate'
        )
        progress_bar.pack(pady=10)
        
        status_label = ttk.Label(progress_dialog, text="Connecting...")
        status_label.pack()
        
        self._log(f"Sending {file_name} ({size_mb:.2f} MB) to {device_name}...")
        
        # Update client progress callback
        def on_progress(filename, progress):
            self.root.after(0, lambda: progress_var.set(progress))
            self.root.after(0, lambda: status_label.config(
                text=f"Transferring: {progress:.1f}%"
            ))
        
        self.file_client.on_progress = on_progress
        
        def send():
            try:
                result = self.file_client.send_file(
                    file_path, device.ip, device.name, self.user_name
                )
                
                self.root.after(0, lambda: self._handle_send_complete(
                    result, device_name, file_name, file_size, progress_dialog
                ))
            except Exception as e:
                self.root.after(0, lambda: self._handle_send_complete(
                    {'success': False, 'error': str(e)},
                    device_name, file_name, file_size, progress_dialog
                ))
        
        threading.Thread(target=send, daemon=True).start()
    
    def _handle_send_complete(self, result, device_name, file_name, file_size, dialog):
        """Handle send completion and close progress dialog."""
        try:
            dialog.destroy()
        except:
            pass
        
        if result['success']:
            self._log(f"File sent successfully to {device_name}")
            messagebox.showinfo(
                "Success",
                f"File '{file_name}' sent successfully to {device_name}!"
            )
            # Log the transfer
            self.db.log_transfer(
                file_name, file_size,
                self.user_name, self.discovery.get_local_ip() if self.discovery else "unknown",
                device_name, "",
                'success'
            )
        else:
            error = result.get('error', 'Unknown error')
            self._log(f"Failed to send file: {error}")
            messagebox.showerror(
                "Transfer Failed",
                f"Failed to send '{file_name}' to {device_name}.\n\nError: {error}\n\nPlease try again."
            )
            self.db.log_transfer(
                file_name, 0,
                self.user_name, "unknown",
                device_name, "",
                'failed'
            )
    
    def _on_transfer_start(self, sender_name: str, sender_ip: str, 
                           file_name: str, file_size: int):
        """Called when receiving file starts."""
        self.root.after(0, lambda: self._log(
            f"Receiving {file_name} ({file_size} bytes) from {sender_name}..."
        ))
    
    def _on_transfer_progress(self, file_name: str, progress: float):
        """Called during file transfer - updates UI with progress."""
        # Progress is now handled in progress dialog
        pass
    
    def _on_transfer_complete(self, sender_name: str, sender_ip: str,
                              file_name: str, file_size: int,
                              success: bool, save_path: str):
        """Called when file transfer completes."""
        if success:
            self.root.after(0, lambda: self._log(
                f"File received: {file_name} from {sender_name} -> {save_path}"
            ))
            # Log the transfer
            self.db.log_transfer(
                file_name, file_size,
                sender_name, sender_ip,
                self.user_name, self.discovery.get_local_ip() if self.discovery else "unknown",
                'success'
            )
        else:
            self.root.after(0, lambda: self._log(
                f"Transfer failed: {file_name} from {sender_name}"
            ))
    
    def _show_history(self):
        """Show connection and transfer history."""
        dialog = tk.Toplevel(self.root)
        dialog.title("History")
        dialog.geometry("600x400")
        
        # Notebook for tabs
        notebook = ttk.Notebook(dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Connections tab
        conn_frame = ttk.Frame(notebook)
        notebook.add(conn_frame, text="Connections")
        
        conn_text = scrolledtext.ScrolledText(conn_frame, wrap=tk.WORD, state=tk.DISABLED)
        conn_text.pack(fill=tk.BOTH, expand=True)
        
        # Transfers tab
        xfer_frame = ttk.Frame(notebook)
        notebook.add(xfer_frame, text="File Transfers")
        
        xfer_text = scrolledtext.ScrolledText(xfer_frame, wrap=tk.WORD, state=tk.DISABLED)
        xfer_text.pack(fill=tk.BOTH, expand=True)
        
        # Load data
        def load_data():
            # Connections
            conn_logs = self.db.get_connection_logs()
            conn_text.config(state=tk.NORMAL)
            conn_text.delete(1.0, tk.END)
            for log in conn_logs:
                conn_text.insert(tk.END, 
                    f"[{log['timestamp']}] {log['device_name']} ({log['device_ip']}) - {log['direction']}\n"
                )
            conn_text.config(state=tk.DISABLED)
            
            # Transfers
            xfer_logs = self.db.get_transfer_logs()
            xfer_text.config(state=tk.NORMAL)
            xfer_text.delete(1.0, tk.END)
            for log in xfer_logs:
                size_kb = log['file_size'] / 1024 if log['file_size'] else 0
                xfer_text.insert(tk.END,
                    f"[{log['timestamp']}] {log['file_name']} ({size_kb:.1f} KB)\n"
                    f"  From: {log['sender_name']} ({log['sender_ip']})\n"
                    f"  To: {log['receiver_name']} ({log['receiver_ip']})\n"
                    f"  Status: {log['status']}\n\n"
                )
            xfer_text.config(state=tk.DISABLED)
        
        load_data()
        
        ttk.Button(dialog, text="Refresh", command=load_data).pack(pady=5)
    
    def _log(self, message: str):
        """Add message to log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def run(self):
        """Run the application."""
        try:
            self.root.mainloop()
        finally:
            self._cleanup()
    
    def _cleanup(self):
        """Cleanup resources."""
        self._go_offline()
        self.db.close()


def main():
    app = LocalShareApp()
    app.run()


if __name__ == "__main__":
    main()
