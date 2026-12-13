
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image, ImageEnhance, ImageTk


#Slider Settings
SLIDERS = {
    "Colour": (0.0, 2.0, 1.0, 0.05),
    "Contrast": (0.0, 2.0, 1.0, 0.05),
    "Sharpness": (0.0, 3.0, 1.0, 0.1),
    "Size (%)": (10, 100, 100, 1),
}

#Connects each adjustment to its Pillow enhancement class
ENHANCERS = {
    "Colour": ImageEnhance.Color,
    "Contrast": ImageEnhance.Contrast,
    "Sharpness": ImageEnhance.Sharpness,
}

#Maximum dimensions of the image preview
PREVIEW_SIZE = (500, 400)


#Image Processing
def apply_edits(image, settings):
    #Resize the image based on the selected percentage
    factor = settings["Size (%)"] / 100
    new_size = (
        max(1, int(image.width * factor)),
        max(1, int(image.height * factor))
    )
    edited = image.resize(new_size, Image.LANCZOS)

    #Apply colour, contrast and sharpness adjustments
    for name, enhancer in ENHANCERS.items():
        edited = enhancer(edited).enhance(settings[name])

    return edited


# GUI
class ImageEditor:
    def __init__(self, root):
        self.root = root
        self.root.title("Interactive Image Editor")

        #Store the original image and its preview
        self.original = None
        self.preview_base = None
        self.preview_photo = None

        #Store edited versions and slider values
        self.saved_versions = []
        self.vars = {}

        self.build_layout()

    #Building the Window
    def build_layout(self):
        #Left side: image preview
        left = tk.Frame(self.root, padx=10, pady=10)
        left.grid(row=0, column=0)

        self.canvas = tk.Canvas(
            left,
            width=PREVIEW_SIZE[0],
            height=PREVIEW_SIZE[1],
            bg="#2b2b2b",
            highlightthickness=0
        )
        self.canvas.pack()

        self.canvas.create_text(
            PREVIEW_SIZE[0] // 2,
            PREVIEW_SIZE[1] // 2,
            text="Click 'Open Image' to begin",
            fill="white",
            font=("Arial", 14),
            tags="placeholder"
        )

        self.info_label = tk.Label(left, text="Output size: -", anchor="w")
        self.info_label.pack(fill="x", pady=(5, 0))

        #Right side: editing controls
        right = tk.Frame(self.root, padx=10, pady=10)
        right.grid(row=0, column=1, sticky="n")

        tk.Button(
            right,
            text="Open Image",
            width=22,
            command=self.open_image
        ).pack(pady=3)

        #Create a slider for each adjustment
        for name, (low, high, default, step) in SLIDERS.items():
            var = tk.DoubleVar(value=default)
            self.vars[name] = var

            tk.Scale(
                right,
                label=name,
                variable=var,
                from_=low,
                to=high,
                resolution=step,
                orient="horizontal",
                length=250,
                command=self.update_preview
            ).pack(pady=2)

        tk.Button(
            right,
            text="Reset Sliders",
            width=22,
            command=self.reset_sliders
        ).pack(pady=3)

        tk.Button(
            right,
            text="Save Current Edit",
            width=22,
            bg="#cfe8cf",
            command=self.save_version
        ).pack(pady=3)

        #List of saved edits
        tk.Label(right, text="Saved versions:").pack(pady=(10, 0))

        self.listbox = tk.Listbox(
            right,
            height=5,
            width=30,
            exportselection=False
        )
        self.listbox.pack()
        self.listbox.bind("<<ListboxSelect>>", self.load_version)

        tk.Button(
            right,
            text="Download Selected / Latest",
            width=22,
            bg="#cfdcf0",
            command=self.download
        ).pack(pady=8)

        #Bottom: status messages
        self.status = tk.StringVar(
            value="Welcome! Open an image to start editing."
        )

        tk.Label(
            self.root,
            textvariable=self.status,
            anchor="w",
            relief="sunken",
            padx=5
        ).grid(row=1, column=0, columnspan=2, sticky="ew")

    #Helpers
    def get_settings(self):
        #Collect the current values of all sliders
        return {name: var.get() for name, var in self.vars.items()}

    def has_image(self):
        #Prevent editing when no image has been opened
        if self.original is None:
            messagebox.showwarning("No image", "Please open an image first.")
            return False
        return True

    #Button Actions
    def open_image(self):
        #Ask the user to select an image
        path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif"),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        try:
            self.original = Image.open(path).convert("RGB")
        except Exception as error:
            messagebox.showerror(
                "Error",
                f"Could not open that file:\n{error}"
            )
            return

        #Create a smaller copy for preview
        self.preview_base = self.original.copy()
        self.preview_base.thumbnail(PREVIEW_SIZE)

        #Clear previous saved edits when a new image is opened
        self.saved_versions.clear()
        self.listbox.delete(0, tk.END)
        self.reset_sliders()

        self.status.set(
            f"Opened {path.split('/')[-1]} "
            f"({self.original.width} x {self.original.height} px)"
        )

    def reset_sliders(self):
        #Restore all sliders to their default values
        for name, (_, _, default, _) in SLIDERS.items():
            self.vars[name].set(default)

        self.update_preview()

    def update_preview(self, _event=None):
        if self.preview_base is None:
            return

        #Apply current settings to the preview image
        settings = self.get_settings()
        preview = apply_edits(self.preview_base, settings)
        self.preview_photo = ImageTk.PhotoImage(preview)

        #Display the updated image on the canvas
        self.canvas.delete("all")
        self.canvas.create_image(
            PREVIEW_SIZE[0] // 2,
            PREVIEW_SIZE[1] // 2,
            image=self.preview_photo
        )

        #Calculate the final image dimensions
        out_w = max(
            1,
            int(self.original.width * settings["Size (%)"] / 100)
        )
        out_h = max(
            1,
            int(self.original.height * settings["Size (%)"] / 100)
        )

        self.info_label.config(
            text=f"Output size: {out_w} x {out_h} px"
        )

    def save_version(self):
        if not self.has_image():
            return

        settings = self.get_settings()

        #Save the edited image using original full resolution
        version = {
            "name": f"Version {len(self.saved_versions) + 1}",
            "settings": settings,
            "image": apply_edits(self.original, settings),
        }

        self.saved_versions.append(version)

        #Add the version and its settings to the list
        self.listbox.insert(
            tk.END,
            f"{version['name']}  "
            f"(C:{settings['Colour']:.2f}  "
            f"Ct:{settings['Contrast']:.2f}  "
            f"Sh:{settings['Sharpness']:.1f}  "
            f"{int(settings['Size (%)'])}%)"
        )

        self.status.set(
            f"{version['name']} saved! Select it from the list to "
            "reload it, or press Download."
        )

    def load_version(self, _event=None):
        #Load the settings from the saved version
        selection = self.listbox.curselection()

        if not selection:
            return

        version = self.saved_versions[selection[0]]

        for name, value in version["settings"].items():
            self.vars[name].set(value)

        self.update_preview()
        self.status.set(f"Loaded {version['name']}.")

    def download(self):
        if not self.saved_versions:
            messagebox.showinfo(
                "Nothing saved",
                "Click 'Save Current Edit' first, then download."
            )
            return

        #Download the selected version or latest if none is selected
        selection = self.listbox.curselection()
        index = selection[0] if selection else len(self.saved_versions) - 1
        version = self.saved_versions[index]

        path = filedialog.asksaveasfilename(
            title="Download image",
            defaultextension=".png",
            initialfile=version["name"].replace(" ", "_").lower(),
            filetypes=[
                ("PNG", "*.png"),
                ("JPEG", "*.jpg"),
                ("Bitmap", "*.bmp")
            ]
        )

        if not path:
            self.status.set("Download cancelled.")
            return

        try:
            version["image"].save(path)
        except Exception as error:
            messagebox.showerror(
                "Error",
                f"Could not save the file:\n{error}"
            )
            return

        self.status.set(f"{version['name']} downloaded to {path}")
        messagebox.showinfo("Done", "Your image was saved successfully!")


# Main
if __name__ == "__main__":
    root = tk.Tk()
    ImageEditor(root)
    root.mainloop()