import customtkinter as ctk
import requests
import threading

# ---------------- Config ----------------
CHANNEL_ID = 123
BASE_URL = "http://"


# ---------------- App ----------------
class TTSApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Discord TTS Controller")
        self.geometry("420x220")
        self.resizable(False, False)

        # Appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Widgets
        self.create_widgets()

    def create_widgets(self):
        # Title label
        self.title_label = ctk.CTkLabel(self, text="Discord TTS Controller", font=ctk.CTkFont(size=18, weight="bold"))
        self.title_label.pack(pady=(15, 10))

        # Text entry
        self.entry = ctk.CTkEntry(self, placeholder_text="Type message to speak...", width=340)
        self.entry.pack(pady=(0, 10))
        self.entry.bind("<Return>", self._on_enter)
        self.entry.bind("<Control-BackSpace>", self._on_ctrl_backspace)

        # Buttons frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=(0, 10))

        # Join button
        self.join_button = ctk.CTkButton(btn_frame, text="Join Voice", width=100, command=self.join_voice)
        self.join_button.grid(row=0, column=0, padx=5)

        # Leave button
        self.leave_button = ctk.CTkButton(btn_frame, text="Leave Voice", width=100, command=self.leave_voice)
        self.leave_button.grid(row=0, column=1, padx=5)

        # Send button
        self.send_button = ctk.CTkButton(btn_frame, text="Send TTS", width=100, command=self.send_tts)
        self.send_button.grid(row=0, column=2, padx=5)

        # Status label
        self.status_label = ctk.CTkLabel(self, text="Ready.", wraplength=380)
        self.status_label.pack(pady=(5, 0))

    def set_status(self, text: str):
        self.status_label.configure(text=text)
        self.update_idletasks()

    def _on_ctrl_backspace(self, event):
        """Delete the word immediately before the insertion cursor."""
        entry = event.widget
        cursor_pos = entry.index("insert")

        if cursor_pos == 0:
            return "break"

        text = entry.get()
        before_cursor = text[:cursor_pos]

        # Find the start of the word to delete
        # First, skip any trailing whitespace
        i = len(before_cursor)
        while i > 0 and before_cursor[i - 1].isspace():
            i -= 1
        # Then, skip the word itself
        while i > 0 and not before_cursor[i - 1].isspace():
            i -= 1

        # Delete from the word start to the cursor position
        entry.delete(i, cursor_pos)
        return "break"

    def join_voice(self):
        """Join voice channel via HTTP"""
        def _do_join():
            try:
                self.set_status("Joining voice channel...")
                response = requests.post(f"{API_URL}/join", timeout=10)
                data = response.json()
                if response.status_code == 200:
                    self.set_status(f"Joined channel {data.get('channel_id', 'N/A')}.")
                else:
                    self.set_status(f"Error: {data.get('error', 'Unknown error')}")
            except Exception as e:
                self.set_status(f"Error joining: {e}")

        threading.Thread(target=_do_join, daemon=True).start()

    def leave_voice(self):
        """Leave voice channel via HTTP"""
        def _do_leave():
            try:
                self.set_status("Leaving voice channel...")
                response = requests.post(f"{API_URL}/leave", timeout=10)
                data = response.json()
                if response.status_code == 200:
                    self.set_status(f"Left channel {data.get('channel_id', 'N/A')}.")
                else:
                    self.set_status(f"Error: {data.get('error', 'Unknown error')}")
            except Exception as e:
                self.set_status(f"Error leaving: {e}")

        threading.Thread(target=_do_leave, daemon=True).start()

    def send_tts(self):
        """Send TTS message via HTTP"""
        text = self.entry.get().strip()
        if not text:
            self.set_status("Please enter some text first.")
            return

        def _do_send():
            try:
                self.set_status("Sending TTS message...")
                response = requests.post(f"{API_URL}/message", json={"text": text}, timeout=20)
                data = response.json()
                if response.status_code == 200:
                    self.set_status(f"TTS sent successfully.")
                    # Clear the entry box after sending
                    self.after(0, lambda: self.entry.delete(0, "end"))
                else:
                    self.set_status(f"Error: {data.get('error', 'Unknown error')}")
            except Exception as e:
                self.set_status(f"Error sending TTS: {e}")

        threading.Thread(target=_do_send, daemon=True).start()

    def _on_enter(self, event):
        self.send_tts()


if __name__ == "__main__":
    app = TTSApp()
    app.mainloop()

