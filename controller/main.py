import requests
import customtkinter as ctk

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

        # Buttons frame
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=(0, 10))

        # Join button
        self.join_button = ctk.CTkButton(btn_frame, text="Join Voice", width=120, command=self.join_voice)
        self.join_button.grid(row=0, column=0, padx=10)

        # Send button
        self.send_button = ctk.CTkButton(btn_frame, text="Send TTS", width=120, command=self.send_tts)
        self.send_button.grid(row=0, column=1, padx=10)

        # Status label
        self.status_label = ctk.CTkLabel(self, text="Ready.", wraplength=380)
        self.status_label.pack(pady=(5, 0))

    def set_status(self, text: str):
        self.status_label.configure(text=text)
        self.update_idletasks()

    def join_voice(self):
        try:
            self.set_status("Joining voice channel...")
            resp = requests.get(f"{BASE_URL}/join/{CHANNEL_ID}", timeout=10)
            if resp.ok:
                data = resp.json()
                self.set_status(f"Joined channel {data.get('channel_id', CHANNEL_ID)}.")
            else:
                self.set_status(f"Join failed: {resp.status_code} {resp.text}")
        except Exception as e:
            self.set_status(f"Error joining: {e}")

    def send_tts(self):
        text = self.entry.get().strip()
        if not text:
            self.set_status("Please enter some text first.")
            return

        try:
            self.set_status("Sending TTS message...")
            payload = {"text": text}
            resp = requests.post(f"{BASE_URL}/message", json=payload, timeout=20)
            if resp.ok:
                data = resp.json()
                self.set_status(f"TTS sent to channel {data.get('channel_id', '')}.")

                # >>> Clear the entry box after sending <<<
                self.entry.delete(0, "end")

            else:
                self.set_status(f"TTS failed: {resp.status_code} {resp.text}")
        except Exception as e:
            self.set_status(f"Error sending TTS: {e}")

    def _on_enter(self, event):
        self.send_tts()


if __name__ == "__main__":
    app = TTSApp()
    app.mainloop()
