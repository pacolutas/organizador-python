import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import threading
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ExifTags

# Intenta importar cv2 para videos. Si no existe, se avisará pero no fallará el resto.
try:
    import cv2
    HAS_CV2 = True
except ImportError:
    HAS_CV2 = False


# Extensiones soportadas
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff'}
VIDEO_EXTS = {'.mp4', '.mov', '.avi', '.mkv', '.webm', '.flv', '.wmv'}

class OrganizadorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Organizador Multimedia Eficiente")
        self.root.geometry("600x450")
        self.root.resizable(False, False)
        
        # Configure grid
        self.root.columnconfigure(0, weight=1)
        
        # UI Elements
        self.lbl_info = ttk.Label(self.root, text="Selecciona la carpeta raíz a organizar:", font=("Inter", 12))
        self.lbl_info.grid(row=0, column=0, pady=(20, 5), padx=20, sticky="w")
        
        self.frame_folder = ttk.Frame(self.root)
        self.frame_folder.grid(row=1, column=0, padx=20, sticky="ew")
        self.frame_folder.columnconfigure(0, weight=1)
        
        self.entry_path = ttk.Entry(self.frame_folder, font=("Inter", 10))
        self.entry_path.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        self.btn_browse = ttk.Button(self.frame_folder, text="Explorar...", command=self.browse_folder)
        self.btn_browse.grid(row=0, column=1)
        
        self.btn_analyze = ttk.Button(self.root, text="1. Analizar Carpeta", command=self.analyze_folder)
        self.btn_analyze.grid(row=2, column=0, pady=(15, 5), padx=20, sticky="ew", ipady=5)
        
        self.btn_start = ttk.Button(self.root, text="2. ¡Comenzar Organización Automática!", command=self.start_organizing, state='disabled')
        self.btn_start.grid(row=3, column=0, pady=(0, 15), padx=20, sticky="ew", ipady=5)
        
        # Progreso
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(self.root, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=4, column=0, padx=20, sticky="ew")
        
        self.lbl_status = ttk.Label(self.root, text="Esperando...")
        self.lbl_status.grid(row=5, column=0, padx=20, pady=5, sticky="w")
        
        # Log
        self.log_area = ScrolledText(self.root, height=10, state='disabled', font=("Consolas", 9))
        self.log_area.grid(row=6, column=0, padx=20, pady=(0, 20), sticky="ew")
        
        self.processing = False
        self.all_files = []      # To store analyzed files
        self.analyzed_dirs = 0   # Count of analyzed subdirectories
        self.base_fotos = ""
        self.base_videos = ""

        if not HAS_CV2:
            self.log("ADVERTENCIA: opencv-python no está instalado. Los videos podrían no analizarse correctamente.")

    def log(self, message):
        def _update():
            self.log_area.configure(state='normal')
            self.log_area.insert(tk.END, message + "\n")
            self.log_area.configure(state='disabled')
            self.log_area.see(tk.END)
        self.root.after(0, _update)

    def browse_folder(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta raíz")
        if folder:
            self.entry_path.delete(0, tk.END)
            self.entry_path.insert(0, folder)

    def is_in_target_folder(self, path, base_folder):
        """Revisa de forma segura si 'path' está dentro de 'base_folder'."""
        try:
            return os.path.commonpath([path, base_folder]) == os.path.abspath(base_folder)
        except ValueError:
            return False

    def analyze_folder(self):
        folder = self.entry_path.get().strip()
        if not folder or not os.path.exists(folder):
            messagebox.showerror("Error", "Por favor selecciona una carpeta válida.")
            return
            
        self.btn_analyze.config(state='disabled')
        self.btn_browse.config(state='disabled')
        self.entry_path.config(state='disabled')
        self.btn_start.config(state='disabled')
        self.progress_var.set(0)
        self.log_area.configure(state='normal')
        self.log_area.delete('1.0', tk.END)
        self.log_area.configure(state='disabled')
        self.lbl_status.config(text="Analizando archivos y subcarpetas...")
        
        threading.Thread(target=self.analyze_process, args=(folder,), daemon=True).start()

    def analyze_process(self, input_folder):
        self.base_fotos = os.path.join(input_folder, "ORGANI-FOTOS")
        self.base_videos = os.path.join(input_folder, "ORGANI-VIDEOS")
        
        self.all_files = []
        self.analyzed_dirs = 0
        file_count = 0
        
        for root, dirs, files in os.walk(input_folder):
            if self.is_in_target_folder(os.path.abspath(root), os.path.abspath(self.base_fotos)) or \
               self.is_in_target_folder(os.path.abspath(root), os.path.abspath(self.base_videos)):
                continue
                
            self.analyzed_dirs += 1
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in IMAGE_EXTS or ext in VIDEO_EXTS:
                    self.all_files.append(os.path.join(root, f))
                    file_count += 1
                    
        def on_analyze_done():
            self.log(f"Análisis Completado:\n * {self.analyzed_dirs} subcarpetas válidas encontradas.\n * {file_count} archivos multimedia listos para organizar.")
            self.lbl_status.config(text=f"Análisis listo: {file_count} archivos encontrados.")
            self.btn_browse.config(state='normal')
            self.entry_path.config(state='normal')
            self.btn_analyze.config(state='normal')
            if file_count > 0:
                self.btn_start.config(state='normal')
            
        self.root.after(0, on_analyze_done)

    def start_organizing(self):
        folder = self.entry_path.get().strip()
        if not self.all_files:
            return
        
        if self.processing:
            return
            
        self.processing = True
        self.btn_start.config(state='disabled')
        self.btn_analyze.config(state='disabled')
        self.btn_browse.config(state='disabled')
        self.entry_path.config(state='disabled')
        self.progress_var.set(0)
        
        # Run in thread to not freeze UI
        threading.Thread(target=self.organize_process, args=(folder,), daemon=True).start()

    def get_orientation(self, width, height):
        # 10% margen para considerar algo cuadrado
        ratio = width / height if height > 0 else 1.0
        if ratio > 1.1:
            return "HORIZONTALES"
        elif ratio < 0.9:
            return "VERTICALES"
        else:
            return "CUADRADAS"

    def get_image_info(self, file_path):
        """Lee el header de la imagen rápido con Pillow para obtener dimensiones. Retorna (orientation)."""
        try:
            with Image.open(file_path) as img:
                # Las imágenes pueden estar rotadas por EXIF tag. Intentamos leer la rotación.
                width, height = img.size
                
                # Check EXIF orientation if available
                exif = None
                if hasattr(img, 'getexif'):
                    exif = img.getexif()
                elif hasattr(img, '_getexif'):
                    exif = img._getexif()
                    
                if exif is not None:
                    # En EXIF, el tag 274 es la Orientación
                    for tag, value in exif.items():
                        if ExifTags.TAGS.get(tag) == 'Orientation':
                            # Orientaciones 5, 6, 7, 8 implican rotación de 90 grados
                            if value in (5, 6, 7, 8):
                                width, height = height, width
                            break

                return self.get_orientation(width, height)
        except Exception:
            return None

    def get_video_info(self, file_path):
        """Usa opencv para leer rápido el header del video."""
        if not HAS_CV2:
            return "HORIZONTALES" # Fallback
        
        try:
            cap = cv2.VideoCapture(file_path)
            if not cap.isOpened():
                return None
            width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            
            # Muchos videos verticales (celular) se graban acostados y tienen rotación de metadata
            # Lamentablemente cv2 no siempre lee el flag de rotación rot, pero esto funcionará en la mayoría
            # Podría ser mejor si la gente graba directamente vertical.
            cap.release()
            return self.get_orientation(width, height)
        except Exception:
            return None

    def process_file(self, root_input, base_out_fotos, base_out_videos, file_path):
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()
        
        # Ignorar archivos temporales o del sistema
        if filename.startswith('.') or filename == 'Thumbs.db':
            return None
            
        orientation = None
        target_base = None
        
        if ext in IMAGE_EXTS:
            orientation = self.get_image_info(file_path)
            target_base = base_out_fotos
            if not orientation:
                orientation = "HORIZONTALES" # Default por si falla la lectura
                
        elif ext in VIDEO_EXTS:
            orientation = self.get_video_info(file_path)
            target_base = base_out_videos
            if not orientation:
                orientation = "HORIZONTALES"

        if target_base and orientation:
            # Crear directorio destino: ej. /VIDEOS/VERTICALES
            dest_dir = os.path.join(target_base, orientation)
            os.makedirs(dest_dir, exist_ok=True)
            
            # Si el archivo origen ya está en el sitio final, no hacer nada
            if os.path.dirname(file_path) == dest_dir:
                return "SKIPPED"

            # Manejo de colisiones: si el archivo existe, no renombrar arbitrariamente, agregamos _counter
            dest_path = os.path.join(dest_dir, filename)
            counter = 1
            name, extension = os.path.splitext(filename)
            while os.path.exists(dest_path) and os.path.abspath(file_path) != os.path.abspath(dest_path):
                dest_path = os.path.join(dest_dir, f"{name}_{counter}{extension}")
                counter += 1
                
            try:
                shutil.move(file_path, dest_path)
                return "MOVED"
            except Exception as e:
                return f"ERROR: {str(e)}"
        
        return "IGNORED"

    def organize_process(self, input_folder):
        self.root.after(0, lambda: self.lbl_status.config(text="Moviendo archivos..."))
        
        total_files = len(self.all_files)
        if total_files == 0:
            self.root.after(0, lambda: self.lbl_status.config(text="No se encontraron archivos."))
            self.root.after(0, self.wrap_up)
            return
            
        self.log(f"\nIniciando movimiento de {total_files} archivos encontrados previamente...")
        
        moved_count = 0
        skipped_count = 0
        
        # Procesamiento multi-hilo para mayor eficiencia (leer headers de fotos/videos es I/O y CPU mixto)
        processed = 0
        
        def update_ui(result):
            nonlocal processed, moved_count, skipped_count
            processed += 1
            if result == "MOVED": moved_count += 1
            elif result == "SKIPPED": skipped_count += 1
            
            # Actulizar UI (solo periodicamente para no colapsar tkinter)
            if processed % 10 == 0 or processed == total_files:
                prog = (processed / total_files) * 100
                self.progress_var.set(prog)
                self.lbl_status.config(text=f"Procesando: {processed}/{total_files} (Movidos: {moved_count})")
        
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = []
            for file_path in self.all_files:
                future = executor.submit(self.process_file, input_folder, self.base_fotos, self.base_videos, file_path)
                future.add_done_callback(lambda f: self.root.after(0, update_ui, f.result()))
                futures.append(future)
                
            # Wait for all
            for future in futures:
                future.result()

        # Fase de limpieza de carpetas vacías
        self.root.after(0, lambda: self.lbl_status.config(text="Limpiando carpetas vacías..."))
        deleted_dirs = 0
        for root_dir, dirs, files in os.walk(input_folder, topdown=False):
            if self.is_in_target_folder(os.path.abspath(root_dir), os.path.abspath(self.base_fotos)) or \
               self.is_in_target_folder(os.path.abspath(root_dir), os.path.abspath(self.base_videos)):
                continue
            
            if os.path.abspath(root_dir) == os.path.abspath(input_folder):
                continue
                
            try:
                if not os.listdir(root_dir):
                    os.rmdir(root_dir)
                    deleted_dirs += 1
            except Exception:
                pass

        self.log(f"\n¡Proceso Finalizado!\nArchivos organizados: {moved_count}\nCarpetas vacías eliminadas: {deleted_dirs}")
        
        def _finish():
            self.lbl_status.config(text="Organización Completada.")
            self.progress_var.set(100)
            self.wrap_up()
            messagebox.showinfo("Éxito", f"¡Organización completada!\nSe organizaron {moved_count} archivos.")
            
        self.root.after(0, _finish)

    def wrap_up(self):
        self.processing = False
        self.btn_analyze.config(state='normal')
        if getattr(self, 'all_files', []):
            self.btn_start.config(state='normal')
        self.btn_browse.config(state='normal')
        self.entry_path.config(state='normal')

if __name__ == "__main__":
    root = tk.Tk()
    app = OrganizadorApp(root)
    root.mainloop()
