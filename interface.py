import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from aircraft import (
    Aircraft,
    LoadAircrafts,
    LoadAircraftPositions,
    SaveAircrafts,
    AddAircrafts,
    RemoveAircrafts,
)
from flight import Flight, TimeToMinutes, FlightDuration, LoadFlights, SaveFlights, AddFlights, RemoveFlights
from airport import Airport, LoadAirports, SaveAirports, AddAirports, RemoveAirports
from airline import (
    Airline,
    LoadAirlineFromFolder,
    AssignAircraftsA,
    AssignAircraftsB,
    AssignAircraftsC,
    SaveEndOfDayAircrafts,
    CountFlightsPerHour,
    LoadCosts,
    CalculateAlgorithmProfit,
    GenerateAircraftPlanPDF,
)

class AirlineApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Airline Manager Pro - Version 3")
        self.geometry("1140x790")
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        self.airline = Airline("OY", [], [], [])
        self.assigned_a = []
        self.unassigned_a = []
        self.assigned_b = []
        self.unassigned_b = []
        self.assigned_c = []
        self.unassigned_c = []
        self.active_algorithm = None
        self.costs = {"TICKET": 0.0, "SALARY": 0.0, "FUELPERMINUTE": 0.0}

        # Paleta de colores
        self.bg_main = "#f3f4f6"
        self.card_bg = "#ffffff"
        self.accent_color = "#2563eb"
        self.success_color = "#10b981"
        self.warning_color = "#f59e0b"
        self.fg_dark = "#1f2937"
        self.fg_muted = "#6b7280"
        self.danger_color = "#dc2626"
        self.input_bg = "#f9fafb"
        self.border_color = "#e5e7eb"

        self.configure(bg=self.bg_main)
        self._apply_custom_styles()

        # Cabecera principal con selector rápido de carpeta OY / BA
        header_frame = tk.Frame(
            self, bg=self.card_bg, pady=12, padx=25,
            highlightbackground=self.border_color, highlightthickness=1
        )
        header_frame.pack(fill="x")

        title_box = tk.Frame(header_frame, bg=self.card_bg)
        title_box.pack(side="left")

        self.lbl_title = tk.Label(
            title_box,
            text="✈ Airline Management System",
            font=("Segoe UI", 17, "bold"),
            bg=self.card_bg,
            fg=self.accent_color
        )
        self.lbl_title.pack(anchor="w")

        self.lbl_subtitle = tk.Label(
            title_box,
            text="Aerolínea activa: Ninguna (carga una carpeta OY / BA o archivos individuales)",
            font=("Segoe UI", 9),
            bg=self.card_bg,
            fg=self.fg_muted
        )
        self.lbl_subtitle.pack(anchor="w")

        # Controles de carga rápida de carpeta (OY / BA)
        folder_box = tk.Frame(header_frame, bg=self.card_bg)
        folder_box.pack(side="right", pady=4)

        tk.Label(
            folder_box, text="Carpeta:", font=("Segoe UI", 9, "bold"),
            bg=self.card_bg, fg=self.fg_muted
        ).pack(side="left", padx=(0, 4))

        self.var_folder = tk.StringVar(value="OY")
        self.combo_folder = ttk.Combobox(
            folder_box, textvariable=self.var_folder, values=["OY", "BA"], width=6, font=("Segoe UI", 9)
        )
        self.combo_folder.pack(side="left", padx=(0, 8))

        tk.Label(
            folder_box, text="Posiciones:", font=("Segoe UI", 9, "bold"),
            bg=self.card_bg, fg=self.fg_muted
        ).pack(side="left", padx=(0, 4))

        self.var_pos_variant = tk.StringVar(value="A")
        self.combo_pos = ttk.Combobox(
            folder_box, textvariable=self.var_pos_variant, values=["A", "B"], state="readonly", width=4, font=("Segoe UI", 9)
        )
        self.combo_pos.pack(side="left", padx=(0, 8))

        tk.Button(
            folder_box, text="📂 Cargar Carpeta", command=self._load_selected_folder,
            bg=self.accent_color, fg="#ffffff", font=("Segoe UI", 9, "bold"),
            relief="flat", cursor="hand2", padx=12, pady=5
        ).pack(side="left", padx=(0, 6))

        tk.Button(
            folder_box, text="🔍 Examinar...", command=self._browse_folder,
            bg=self.card_bg, fg=self.fg_dark, font=("Segoe UI", 9, "bold"),
            relief="solid", bd=1, cursor="hand2", padx=10, pady=4
        ).pack(side="left")

        # Contenedor de pestañas
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=20, pady=15)

        self.tab_aircrafts = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)
        self.tab_flights = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)
        self.tab_airports = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)
        self.tab_assign = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)
        self.tab_profit = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)
        self.tab_plot = tk.Frame(notebook, bg=self.bg_main, padx=15, pady=15)

        notebook.add(self.tab_aircrafts, text="  🛩 Flota  ")
        notebook.add(self.tab_flights, text="  🛫 Operaciones  ")
        notebook.add(self.tab_airports, text="  🌍 Aeropuertos  ")
        notebook.add(self.tab_assign, text="  ⚙ Asignación (A / B / C)  ")
        notebook.add(self.tab_profit, text="  💰 Beneficios  ")
        notebook.add(self.tab_plot, text="  📊 Análisis y Rutas  ")

        self._build_aircraft_tab()
        self._build_flight_tab()
        self._build_airport_tab()
        self._build_assignment_tab()
        self._build_profit_tab()
        self._build_plot_tab()

        # Si existe la carpeta OY al iniciar, la carga automáticamente
        if os.path.isdir("OY"):
            self._load_folder_data("OY")

    def _apply_custom_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TNotebook", background=self.bg_main, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background="#e5e7eb",
            foreground=self.fg_dark,
            padding=[14, 8],
            font=("Segoe UI", 10, "bold"),
            borderwidth=0
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.accent_color)],
            foreground=[("selected", "#ffffff")]
        )

        style.configure(
            "Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground=self.fg_dark,
            rowheight=28,
            font=("Segoe UI", 9),
            borderwidth=1,
            relief="solid"
        )
        style.configure(
            "Treeview.Heading",
            background="#f3f4f6",
            foreground=self.fg_dark,
            font=("Segoe UI", 9, "bold"),
            relief="flat"
        )
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#1e40af")])

    def _load_selected_folder(self):
        folder = self.var_folder.get().strip()
        if not folder:
            messagebox.showwarning("Aviso", "Escribe o selecciona el nombre de la carpeta (ej. OY o BA).")
            return
        self._load_folder_data(folder)

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Seleccionar carpeta de aerolínea (OY / BA)")
        if folder:
            self.var_folder.set(os.path.basename(folder))
            self._load_folder_data(folder)

    def _load_folder_data(self, folder_path):
        if not os.path.isdir(folder_path):
            messagebox.showerror("Error", f"No se encontró la carpeta '{folder_path}'.")
            return

        variant = self.var_pos_variant.get().strip().upper() or "A"
        self.airline = LoadAirlineFromFolder(folder_path, position_variant=variant)

        # Cargar Costs.txt (o costs.txt) desde la carpeta activa
        costs_path = os.path.join(folder_path, "Costs.txt")
        if not os.path.exists(costs_path):
            costs_path = os.path.join(folder_path, "costs.txt")
        if os.path.exists(costs_path):
            self.costs = LoadCosts(costs_path)
            self.airline.costs = dict(self.costs)
        elif hasattr(self.airline, "costs") and self.airline.costs:
            self.costs = dict(self.airline.costs)

        self._sync_cost_entries()
        self._reset_assignments()
        self._clear_plot()

        self._update_aircraft_table()
        self._update_flight_table()
        self._update_airport_table()
        self._calculate_and_show_profits()

        self.lbl_subtitle.config(
            text=f"Aerolínea activa: {self.airline.name} (Posiciones {variant}) | "
                 f"{len(self.airline.fleet)} aviones, "
                 f"{len(self.airline.operations)} vuelos, "
                 f"{len(self.airline.airports)} aeropuertos"
        )

    # ---------------------------------------------------------
    # PESTAÑA AIRCRAFTS
    # ---------------------------------------------------------
    def _build_aircraft_tab(self):
        card_form = tk.Frame(
            self.tab_aircrafts, bg=self.card_bg, padx=15, pady=15,
            highlightbackground=self.border_color, highlightthickness=1
        )
        card_form.pack(fill="x", pady=(0, 15))

        tk.Label(
            card_form, text="Añadir Nuevo Avión", font=("Segoe UI", 11, "bold"),
            bg=self.card_bg, fg=self.fg_dark
        ).grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 10))

        labels = ["Callsign", "Tipo", "Capacidad", "Ubicación Inicial (ICAO)"]
        for idx, text in enumerate(labels):
            tk.Label(
                card_form, text=text, font=("Segoe UI", 9, "bold"),
                bg=self.card_bg, fg=self.fg_muted
            ).grid(row=1, column=idx, sticky="w")

        self.ent_ac_callsign = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, font=("Segoe UI", 10))
        self.ent_ac_type = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, font=("Segoe UI", 10))
        self.ent_ac_cap = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, font=("Segoe UI", 10))
        self.ent_ac_loc = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, font=("Segoe UI", 10))

        for idx, ent in enumerate([self.ent_ac_callsign, self.ent_ac_type, self.ent_ac_cap, self.ent_ac_loc]):
            ent.grid(row=2, column=idx, padx=(0, 10), pady=5, ipady=4)

        tk.Button(
            card_form, text="+ Añadir Avión", command=self._add_aircraft, bg=self.accent_color,
            fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=15, pady=4
        ).grid(row=2, column=4, padx=10, pady=5)

        self.tree_ac = ttk.Treeview(self.tab_aircrafts, columns=("Callsign", "Type", "Capacity", "Location"), show="headings")
        self.tree_ac.heading("Callsign", text="CALLSIGN")
        self.tree_ac.heading("Type", text="TIPO DE AVIÓN")
        self.tree_ac.heading("Capacity", text="CAPACIDAD DE PASAJEROS")
        self.tree_ac.heading("Location", text="UBICACIÓN INICIAL")
        for col in ("Callsign", "Type", "Capacity", "Location"):
            self.tree_ac.column(col, anchor="center")
        self.tree_ac.pack(fill="both", expand=True)

        actions_frame = tk.Frame(self.tab_aircrafts, bg=self.bg_main, pady=10)
        actions_frame.pack(fill="x")

        tk.Button(
            actions_frame, text="📁 Cargar Aircrafts.txt", command=self._load_aircrafts, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            actions_frame, text="📍 Cargar Posiciones (A/B)", command=self._load_positions_file, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            actions_frame, text="💾 Guardar Fichero", command=self._save_aircrafts, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left")
        tk.Button(
            actions_frame, text="🗑 Eliminar Selección", command=self._remove_aircraft, bg=self.danger_color,
            fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=5
        ).pack(side="right")

    def _update_aircraft_table(self):
        for item in self.tree_ac.get_children():
            self.tree_ac.delete(item)
        for ac in self.airline.fleet:
            self.tree_ac.insert("", "end", values=(ac.callsign, ac.type, ac.capacity, ac.location))
        self._refresh_aircraft_selector()

    def _add_aircraft(self):
        cs = self.ent_ac_callsign.get().strip().upper()
        tp = self.ent_ac_type.get().strip()
        cap = self.ent_ac_cap.get().strip()
        loc = self.ent_ac_loc.get().strip().upper()
        if cs and tp and cap.isdigit() and loc:
            AddAircrafts(self.airline.fleet, Aircraft(cs, tp, int(cap), loc))
            self._update_aircraft_table()
            for ent in (self.ent_ac_callsign, self.ent_ac_type, self.ent_ac_cap, self.ent_ac_loc):
                ent.delete(0, tk.END)
        else:
            messagebox.showerror("Error", "Comprueba los datos ingresados (incluyendo ubicación ICAO).")

    def _remove_aircraft(self):
        selected = self.tree_ac.selection()
        if selected:
            callsign = self.tree_ac.item(selected[0])["values"][0]
            RemoveAircrafts(self.airline.fleet, str(callsign))
            self._update_aircraft_table()

    def _load_aircrafts(self):
        fn = filedialog.askopenfilename(title="Cargar Aircrafts.txt", filetypes=[("Text files", "*.txt")])
        if fn:
            old_positions = {ac.callsign: ac.location for ac in self.airline.fleet if ac.location != "UNKNOWN"}
            new_fleet = LoadAircrafts(fn)
            if not new_fleet:
                messagebox.showerror("Error al leer aviones", f"No se pudieron cargar aviones de:\n{fn}")
                return
            for ac in new_fleet:
                if ac.location == "UNKNOWN" and ac.callsign in old_positions:
                    ac.location = old_positions[ac.callsign]
            self.airline.fleet = new_fleet
            self._reset_assignments()
            self._update_aircraft_table()

    def _load_positions_file(self):
        if not self.airline.fleet:
            messagebox.showwarning("Aviso", "Carga primero Aircrafts.txt antes de asignar posiciones.")
            return
        fn = filedialog.askopenfilename(title="Cargar AircraftInitialPositions_A/B.txt", filetypes=[("Text files", "*.txt")])
        if fn:
            positions = LoadAircraftPositions(fn)
            if not positions:
                messagebox.showerror("Error", "El archivo seleccionado no contiene posiciones válidas.")
                return
            for ac in self.airline.fleet:
                if ac.callsign in positions:
                    ac.location = positions[ac.callsign]
            self._reset_assignments()
            self._update_aircraft_table()

    def _save_aircrafts(self):
        fn = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if fn:
            SaveAircrafts(self.airline.fleet, fn)
            messagebox.showinfo("Éxito", "Lista de aviones guardada.")

    # ---------------------------------------------------------
    # PESTAÑA OPERATIONS
    # ---------------------------------------------------------
    def _build_flight_tab(self):
        card_form = tk.Frame(
            self.tab_flights, bg=self.card_bg, padx=15, pady=15,
            highlightbackground=self.border_color, highlightthickness=1
        )
        card_form.pack(fill="x", pady=(0, 15))

        tk.Label(
            card_form, text="Programar Vuelo", font=("Segoe UI", 11, "bold"),
            bg=self.card_bg, fg=self.fg_dark
        ).grid(row=0, column=0, columnspan=7, sticky="w", pady=(0, 10))

        labels = ["ID Vuelo", "Origen", "Destino", "Hora Dep.", "Hora Arr.", "Pasajeros"]
        for idx, text in enumerate(labels):
            tk.Label(
                card_form, text=text, font=("Segoe UI", 8, "bold"),
                bg=self.card_bg, fg=self.fg_muted
            ).grid(row=1, column=idx, sticky="w")

        self.ent_fl_id = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))
        self.ent_fl_dep = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))
        self.ent_fl_arr = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))
        self.ent_fl_deptime = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))
        self.ent_fl_arrtime = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))
        self.ent_fl_pax = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=9, font=("Segoe UI", 10))

        entries = [self.ent_fl_id, self.ent_fl_dep, self.ent_fl_arr, self.ent_fl_deptime, self.ent_fl_arrtime, self.ent_fl_pax]
        for idx, ent in enumerate(entries):
            ent.grid(row=2, column=idx, padx=(0, 8), pady=5, ipady=4)

        tk.Button(
            card_form, text="+ Añadir", command=self._add_flight, bg=self.accent_color, fg="#ffffff",
            font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=15, pady=4
        ).grid(row=2, column=6, padx=5, pady=5)

        cols = ("ID", "DepAir", "ArrAir", "DepTime", "ArrTime", "Passengers", "Duration")
        self.tree_fl = ttk.Treeview(self.tab_flights, columns=cols, show="headings")
        headings = ["ID VUELO", "ORIGEN", "DESTINO", "SALIDA", "LLEGADA", "PASAJEROS", "DURACIÓN"]
        for c, h in zip(cols, headings):
            self.tree_fl.heading(c, text=h)
            self.tree_fl.column(c, width=100, anchor="center")
        self.tree_fl.pack(fill="both", expand=True)

        actions_frame = tk.Frame(self.tab_flights, bg=self.bg_main, pady=10)
        actions_frame.pack(fill="x")

        tk.Button(
            actions_frame, text="📁 Cargar Operations.txt", command=self._load_operations, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            actions_frame, text="💾 Guardar Fichero", command=self._save_operations, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left")
        tk.Button(
            actions_frame, text="🗑 Eliminar Selección", command=self._remove_flight, bg=self.danger_color,
            fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=5
        ).pack(side="right")

    def _update_flight_table(self):
        for item in self.tree_fl.get_children():
            self.tree_fl.delete(item)
        for fl in self.airline.operations:
            dur = FlightDuration(fl)
            dur_str = f"{dur} min" if dur != -1 else "Error"
            self.tree_fl.insert(
                "", "end",
                values=(fl.ID, fl.DepartureAirport, fl.ArrivalAirport, fl.DepartureTime, fl.ArrivalTime, fl.Passangers, dur_str)
            )

    def _add_flight(self):
        fl_id = self.ent_fl_id.get().strip().upper()
        dep = self.ent_fl_dep.get().strip().upper()
        arr = self.ent_fl_arr.get().strip().upper()
        dtime = self.ent_fl_deptime.get().strip()
        atime = self.ent_fl_arrtime.get().strip()
        pax = self.ent_fl_pax.get().strip()

        if fl_id and dep and arr and TimeToMinutes(dtime) != -1 and TimeToMinutes(atime) != -1 and pax.isdigit():
            AddFlights(self.airline.operations, Flight(fl_id, dep, arr, dtime, atime, int(pax)))
            self._update_flight_table()
            for ent in [self.ent_fl_id, self.ent_fl_dep, self.ent_fl_arr, self.ent_fl_deptime, self.ent_fl_arrtime, self.ent_fl_pax]:
                ent.delete(0, tk.END)
        else:
            messagebox.showerror("Error", "Revisa el formato de la hora (HH:MM) o los pasajeros.")

    def _remove_flight(self):
        selected = self.tree_fl.selection()
        if selected:
            fl_id = self.tree_fl.item(selected[0])["values"][0]
            RemoveFlights(self.airline.operations, str(fl_id))
            self._update_flight_table()

    def _load_operations(self):
        fn = filedialog.askopenfilename(title="Cargar Operations.txt", filetypes=[("Text files", "*.txt")])
        if fn:
            new_ops = LoadFlights(fn)
            if not new_ops:
                messagebox.showerror("Error al leer vuelos", f"No se pudieron cargar vuelos de:\n{fn}")
                return
            self.airline.operations = new_ops
            self._reset_assignments()
            self._update_flight_table()

    def _save_operations(self):
        fn = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if fn:
            SaveFlights(self.airline.operations, fn)
            messagebox.showinfo("Éxito", "Lista de operaciones guardada.")

    # ---------------------------------------------------------
    # PESTAÑA AIRPORTS (CON TASA AEROPORTUARIA)
    # ---------------------------------------------------------
    def _build_airport_tab(self):
        card_form = tk.Frame(
            self.tab_airports, bg=self.card_bg, padx=15, pady=15,
            highlightbackground=self.border_color, highlightthickness=1
        )
        card_form.pack(fill="x", pady=(0, 15))

        tk.Label(
            card_form, text="Añadir Aeropuerto", font=("Segoe UI", 11, "bold"),
            bg=self.card_bg, fg=self.fg_dark
        ).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 10))

        labels = ["Código ICAO", "Latitud", "Longitud", "Descripción (opcional)", "Tasa (€)"]
        for idx, text in enumerate(labels):
            tk.Label(
                card_form, text=text, font=("Segoe UI", 9, "bold"),
                bg=self.card_bg, fg=self.fg_muted
            ).grid(row=1, column=idx, sticky="w")

        self.ent_ap_code = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=10, font=("Segoe UI", 10))
        self.ent_ap_lat = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=12, font=("Segoe UI", 10))
        self.ent_ap_lon = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=12, font=("Segoe UI", 10))
        self.ent_ap_desc = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=22, font=("Segoe UI", 10))
        self.ent_ap_tax = tk.Entry(card_form, bg=self.input_bg, fg=self.fg_dark, relief="solid", bd=1, width=10, font=("Segoe UI", 10))

        for idx, ent in enumerate([self.ent_ap_code, self.ent_ap_lat, self.ent_ap_lon, self.ent_ap_desc, self.ent_ap_tax]):
            ent.grid(row=2, column=idx, padx=(0, 10), pady=5, ipady=4)

        tk.Button(
            card_form, text="+ Añadir Aeropuerto", command=self._add_airport, bg=self.accent_color,
            fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=15, pady=4
        ).grid(row=2, column=5, padx=10, pady=5)

        cols_ap = ("Code", "Latitude", "Longitude", "Description", "Tax")
        self.tree_ap = ttk.Treeview(self.tab_airports, columns=cols_ap, show="headings")
        self.tree_ap.heading("Code", text="CÓDIGO ICAO")
        self.tree_ap.heading("Latitude", text="LATITUD")
        self.tree_ap.heading("Longitude", text="LONGITUD")
        self.tree_ap.heading("Description", text="DESCRIPCIÓN")
        self.tree_ap.heading("Tax", text="TASA (€)")
        for col in cols_ap:
            self.tree_ap.column(col, anchor="center")
        self.tree_ap.pack(fill="both", expand=True)

        actions_frame = tk.Frame(self.tab_airports, bg=self.bg_main, pady=10)
        actions_frame.pack(fill="x")

        tk.Button(
            actions_frame, text="📁 Cargar Airports.txt", command=self._load_airports, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left", padx=(0, 10))
        tk.Button(
            actions_frame, text="💾 Guardar Fichero", command=self._save_airports, bg=self.card_bg,
            fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="left")
        tk.Button(
            actions_frame, text="🗑 Eliminar Selección", command=self._remove_airport, bg=self.danger_color,
            fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=5
        ).pack(side="right")

    def _update_airport_table(self):
        for item in self.tree_ap.get_children():
            self.tree_ap.delete(item)
        for ap in self.airline.airports:
            self.tree_ap.insert(
                "", "end",
                values=(ap.code, round(ap.latitude, 4), round(ap.longitude, 4), ap.description, f"{ap.tax:.2f}")
            )

    def _add_airport(self):
        code = self.ent_ap_code.get().strip().upper()
        desc = self.ent_ap_desc.get().strip()
        tax_str = self.ent_ap_tax.get().strip()
        try:
            lat = float(self.ent_ap_lat.get().strip())
            lon = float(self.ent_ap_lon.get().strip())
            tax = float(tax_str) if tax_str else 0.0
        except ValueError:
            messagebox.showerror("Error", "Latitud, longitud y tasa deben ser valores numéricos.")
            return

        if not code:
            messagebox.showerror("Error", "Introduce el código ICAO del aeropuerto.")
            return

        AddAirports(self.airline.airports, Airport(code, lat, lon, desc, tax))
        self._update_airport_table()
        for ent in (self.ent_ap_code, self.ent_ap_lat, self.ent_ap_lon, self.ent_ap_desc, self.ent_ap_tax):
            ent.delete(0, tk.END)

    def _remove_airport(self):
        selected = self.tree_ap.selection()
        if selected:
            code = self.tree_ap.item(selected[0])["values"][0]
            RemoveAirports(self.airline.airports, str(code))
            self._update_airport_table()

    def _load_airports(self):
        fn = filedialog.askopenfilename(title="Cargar Airports.txt", filetypes=[("Text files", "*.txt")])
        if fn:
            new_airports = LoadAirports(fn)
            if not new_airports:
                messagebox.showerror("Error al leer aeropuertos", f"No se pudieron cargar aeropuertos de:\n{fn}")
                return
            self.airline.airports = new_airports
            self._update_airport_table()

    def _save_airports(self):
        fn = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if fn:
            SaveAirports(self.airline.airports, fn)
            messagebox.showinfo("Éxito", "Lista de aeropuertos guardada.")

    # ---------------------------------------------------------
    # PESTAÑA ASIGNACIÓN (ALGORITMOS A, B, C + FIN DE DÍA + PDF)
    # ---------------------------------------------------------
    def _build_assignment_tab(self):
        control_card = tk.Frame(
            self.tab_assign, bg=self.card_bg, padx=15, pady=12,
            highlightbackground=self.border_color, highlightthickness=1
        )
        control_card.pack(fill="x", pady=(0, 10))

        tk.Button(
            control_card, text="▶ Algoritmo A (1 vuelo)", command=self._run_algorithm_a,
            bg=self.accent_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=6
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            control_card, text="▶ Algoritmo B (2 vuelos + 2h)", command=self._run_algorithm_b,
            bg=self.success_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=6
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            control_card, text="▶ Algoritmo C (2 vuelos + retrasos)", command=self._run_algorithm_c,
            bg=self.warning_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=10, pady=6
        ).pack(side="left", padx=(0, 12))

        tk.Button(
            control_card, text="💾 Guardar Flota Fin de Día", command=self._save_eod_aircrafts,
            bg=self.card_bg, fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=5
        ).pack(side="right")

        # Barra secundaria para exportar PDF de un avión
        pdf_card = tk.Frame(
            self.tab_assign, bg=self.card_bg, padx=15, pady=8,
            highlightbackground=self.border_color, highlightthickness=1
        )
        pdf_card.pack(fill="x", pady=(0, 10))

        tk.Label(
            pdf_card, text="📄 Exportar Plan Diario en PDF para el avión:",
            font=("Segoe UI", 9, "bold"), bg=self.card_bg, fg=self.fg_dark
        ).pack(side="left", padx=(0, 8))

        self.var_pdf_ac = tk.StringVar()
        self.combo_pdf_ac = ttk.Combobox(pdf_card, textvariable=self.var_pdf_ac, state="readonly", width=12)
        self.combo_pdf_ac.pack(side="left", padx=(0, 8))

        tk.Button(
            pdf_card, text="Generar PDF", command=self._export_aircraft_pdf,
            bg=self.accent_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12, pady=4
        ).pack(side="left")

        self.lbl_assign_summary = tk.Label(
            self.tab_assign, text="Ejecuta el Algoritmo A, B o C para ver los vuelos asignados y no asignados.",
            font=("Segoe UI", 10, "bold"), bg=self.bg_main, fg=self.fg_dark
        )
        self.lbl_assign_summary.pack(anchor="w", pady=(0, 6))

        tk.Label(
            self.tab_assign, text="Vuelos Asignados", font=("Segoe UI", 9, "bold"),
            bg=self.bg_main, fg=self.fg_muted
        ).pack(anchor="w")
        cols_as = ("ID", "Route", "Schedule", "Delay", "Passengers", "Aircraft", "Capacity")
        self.tree_assigned = ttk.Treeview(self.tab_assign, columns=cols_as, show="headings", height=7)
        as_titles = ["ID VUELO", "RUTA", "HORARIO", "RETRASO", "PASAJEROS", "AVIÓN ASIGNADO", "CAPACIDAD"]
        for col, title in zip(cols_as, as_titles):
            self.tree_assigned.heading(col, text=title)
            self.tree_assigned.column(col, anchor="center", width=115)
        self.tree_assigned.pack(fill="both", expand=True, pady=(2, 8))

        tk.Label(
            self.tab_assign, text="Vuelos No Asignados", font=("Segoe UI", 9, "bold"),
            bg=self.bg_main, fg=self.fg_muted
        ).pack(anchor="w")
        cols_un = ("ID", "Route", "Schedule", "Passengers")
        self.tree_unassigned = ttk.Treeview(self.tab_assign, columns=cols_un, show="headings", height=5)
        for col, title in zip(cols_un, ["ID VUELO", "RUTA", "HORARIO", "PASAJEROS"]):
            self.tree_unassigned.heading(col, text=title)
            self.tree_unassigned.column(col, anchor="center", width=180)
        self.tree_unassigned.pack(fill="both", expand=True, pady=(2, 0))

    def _get_flight_delay(self, flight):
        return getattr(flight, "delay", getattr(flight, "Delay", 0))

    def _run_algorithm_a(self):
        self.assigned_a, self.unassigned_a = AssignAircraftsA(self.airline)
        self.active_algorithm = "A"
        self.lbl_assign_summary.config(
            text=f"[{self.airline.name}] Algoritmo A completado: {len(self.assigned_a)} asignados | {len(self.unassigned_a)} no asignados"
        )
        self._update_assignment_tables(self.assigned_a, self.unassigned_a)

    def _run_algorithm_b(self):
        self.assigned_b, self.unassigned_b = AssignAircraftsB(self.airline)
        self.active_algorithm = "B"
        self.lbl_assign_summary.config(
            text=f"[{self.airline.name}] Algoritmo B completado: {len(self.assigned_b)} asignados | {len(self.unassigned_b)} no asignados"
        )
        self._update_assignment_tables(self.assigned_b, self.unassigned_b)

    def _run_algorithm_c(self):
        self.assigned_c, self.unassigned_c = AssignAircraftsC(self.airline)
        self.active_algorithm = "C"
        delayed_count = sum(1 for fl, _ in self.assigned_c if self._get_flight_delay(fl) > 0)
        self.lbl_assign_summary.config(
            text=f"[{self.airline.name}] Algoritmo C completado: {len(self.assigned_c)} asignados "
                 f"({delayed_count} retrasados) | {len(self.unassigned_c)} no asignados"
        )
        self._update_assignment_tables(self.assigned_c, self.unassigned_c)

    def _update_assignment_tables(self, assigned_list, unassigned_list):
        for item in self.tree_assigned.get_children():
            self.tree_assigned.delete(item)
        for flight, ac in assigned_list:
            delay_val = self._get_flight_delay(flight)
            delay_str = f"+{delay_val} min" if delay_val > 0 else "En hora"
            self.tree_assigned.insert(
                "", "end",
                values=(
                    flight.ID,
                    f"{flight.DepartureAirport} -> {flight.ArrivalAirport}",
                    f"{flight.DepartureTime} - {flight.ArrivalTime}",
                    delay_str,
                    flight.Passangers,
                    f"{ac.callsign} ({ac.type})",
                    ac.capacity,
                )
            )

        for item in self.tree_unassigned.get_children():
            self.tree_unassigned.delete(item)
        for flight in unassigned_list:
            self.tree_unassigned.insert(
                "", "end",
                values=(
                    flight.ID,
                    f"{flight.DepartureAirport} -> {flight.ArrivalAirport}",
                    f"{flight.DepartureTime} - {flight.ArrivalTime}",
                    flight.Passangers,
                )
            )

    def _get_active_assigned_list(self):
        if self.active_algorithm == "A":
            return self.assigned_a, "Algorithm A"
        elif self.active_algorithm == "B":
            return self.assigned_b, "Algorithm B"
        elif self.active_algorithm == "C":
            return self.assigned_c, "Algorithm C"
        return None, None

    def _save_eod_aircrafts(self):
        assigned, alg_label = self._get_active_assigned_list()
        if assigned is None:
            messagebox.showwarning("Aviso", "Ejecuta primero el Algoritmo A, B o C.")
            return

        fn = filedialog.asksaveasfilename(
            title="Guardar Flota Fin de Día",
            defaultextension=".txt",
            initialfile=f"{self.airline.name}_aircrafts_next_day.txt",
            filetypes=[("Text files", "*.txt")]
        )
        if fn:
            SaveEndOfDayAircrafts(self.airline, assigned, fn)
            messagebox.showinfo(
                "Éxito",
                f"Ubicaciones de fin de día ({self.airline.name} - {alg_label}) guardadas correctamente."
            )

    def _export_aircraft_pdf(self):
        callsign = self.var_pdf_ac.get().strip()
        if not callsign:
            messagebox.showwarning("Aviso", "Selecciona un avión de la flota primero.")
            return

        assigned, alg_label = self._get_active_assigned_list()
        if assigned is None:
            self._run_algorithm_c()
            assigned, alg_label = self._get_active_assigned_list()

        fn = filedialog.asksaveasfilename(
            title="Guardar Plan Diario en PDF",
            defaultextension=".pdf",
            initialfile=f"FlightPlan_{self.airline.name}_{callsign}_{self.active_algorithm}.pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        if fn:
            ok = GenerateAircraftPlanPDF(self.airline, assigned, callsign, fn, alg_label, self.costs)
            if ok:
                messagebox.showinfo("PDF Generado", f"Plan de vuelo guardado en:\n{fn}")

    def _reset_assignments(self):
        self.assigned_a, self.unassigned_a = [], []
        self.assigned_b, self.unassigned_b = [], []
        self.assigned_c, self.unassigned_c = [], []
        self.active_algorithm = None
        self.lbl_assign_summary.config(text="Datos actualizados. Vuelve a ejecutar el Algoritmo A, B o C.")
        self._update_assignment_tables([], [])

    # ---------------------------------------------------------
    # PESTAÑA BENEFICIOS (VERSIÓN 3)
    # ---------------------------------------------------------
    def _build_profit_tab(self):
        cost_card = tk.Frame(
            self.tab_profit, bg=self.card_bg, padx=15, pady=12,
            highlightbackground=self.border_color, highlightthickness=1
        )
        cost_card.pack(fill="x", pady=(0, 12))

        tk.Label(
            cost_card, text="Parámetros Económicos (Costs.txt):", font=("Segoe UI", 10, "bold"),
            bg=self.card_bg, fg=self.fg_dark
        ).pack(side="left", padx=(0, 12))

        tk.Label(cost_card, text="TICKET (€):", font=("Segoe UI", 9, "bold"), bg=self.card_bg, fg=self.fg_muted).pack(side="left")
        self.ent_cost_ticket = tk.Entry(cost_card, width=8, bg=self.input_bg, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_cost_ticket.pack(side="left", padx=(4, 10))

        tk.Label(cost_card, text="SALARY (€/vuelo):", font=("Segoe UI", 9, "bold"), bg=self.card_bg, fg=self.fg_muted).pack(side="left")
        self.ent_cost_salary = tk.Entry(cost_card, width=8, bg=self.input_bg, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_cost_salary.pack(side="left", padx=(4, 10))

        tk.Label(cost_card, text="FUEL/MIN (€):", font=("Segoe UI", 9, "bold"), bg=self.card_bg, fg=self.fg_muted).pack(side="left")
        self.ent_cost_fuel = tk.Entry(cost_card, width=8, bg=self.input_bg, relief="solid", bd=1, font=("Segoe UI", 9))
        self.ent_cost_fuel.pack(side="left", padx=(4, 12))

        tk.Button(
            cost_card, text="📁 Cargar Costs.txt", command=self._load_costs_dialog,
            bg=self.card_bg, fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=10, pady=4
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            cost_card, text="💰 Calcular Beneficios (A vs B vs C)", command=self._calculate_and_show_profits,
            bg=self.success_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12, pady=5
        ).pack(side="right")

        self._sync_cost_entries()

        cols_pr = ("Algorithm", "Flights", "Revenue", "Salary", "Fuel", "Taxes", "Expenses", "Profit")
        self.tree_profit = ttk.Treeview(self.tab_profit, columns=cols_pr, show="headings", height=4)
        pr_titles = ["ALGORITMO", "VUELOS", "INGRESOS (€)", "TRIPULACIÓN (€)", "COMBUSTIBLE (€)", "TASAS (€)", "GASTOS TOTALES (€)", "BENEFICIO NETO (€)"]
        for col, title in zip(cols_pr, pr_titles):
            self.tree_profit.heading(col, text=title)
            self.tree_profit.column(col, anchor="center", width=125)
        self.tree_profit.pack(fill="x", pady=(0, 12))

        self.profit_plot_container = tk.Frame(
            self.tab_profit, bg=self.card_bg,
            highlightbackground=self.border_color, highlightthickness=1
        )
        self.profit_plot_container.pack(fill="both", expand=True)

    def _sync_cost_entries(self):
        if not hasattr(self, "ent_cost_ticket"):
            return
        self.ent_cost_ticket.delete(0, tk.END)
        self.ent_cost_ticket.insert(0, str(self.costs.get("TICKET", 0.0)))
        self.ent_cost_salary.delete(0, tk.END)
        self.ent_cost_salary.insert(0, str(self.costs.get("SALARY", 0.0)))
        self.ent_cost_fuel.delete(0, tk.END)
        self.ent_cost_fuel.insert(0, str(self.costs.get("FUELPERMINUTE", 0.0)))

    def _load_costs_dialog(self):
        fn = filedialog.askopenfilename(title="Seleccionar Costs.txt", filetypes=[("Text files", "*.txt")])
        if fn:
            self.costs = LoadCosts(fn)
            self._sync_cost_entries()
            self._calculate_and_show_profits()

    def _calculate_and_show_profits(self):
        try:
            self.costs["TICKET"] = float(self.ent_cost_ticket.get().strip())
            self.costs["SALARY"] = float(self.ent_cost_salary.get().strip())
            self.costs["FUELPERMINUTE"] = float(self.ent_cost_fuel.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Los valores de TICKET, SALARY y FUELPERMINUTE deben ser numéricos.")
            return

        if not self.assigned_a and not self.unassigned_a:
            self.assigned_a, self.unassigned_a = AssignAircraftsA(self.airline)
        if not self.assigned_b and not self.unassigned_b:
            self.assigned_b, self.unassigned_b = AssignAircraftsB(self.airline)
        if not self.assigned_c and not self.unassigned_c:
            self.assigned_c, self.unassigned_c = AssignAircraftsC(self.airline)

        res_a = CalculateAlgorithmProfit(self.airline, self.assigned_a, self.costs)
        res_b = CalculateAlgorithmProfit(self.airline, self.assigned_b, self.costs)
        res_c = CalculateAlgorithmProfit(self.airline, self.assigned_c, self.costs)

        for item in self.tree_profit.get_children():
            self.tree_profit.delete(item)

        for name, data in [("Algoritmo A", res_a), ("Algoritmo B", res_b), ("Algoritmo C", res_c)]:
            self.tree_profit.insert(
                "", "end",
                values=(
                    name,
                    data["flights_count"],
                    f"{data['revenue']:.2f}",
                    f"{data['salary_cost']:.2f}",
                    f"{data['fuel_cost']:.2f}",
                    f"{data['tax_cost']:.2f}",
                    f"{data['expenses']:.2f}",
                    f"{data['profit']:.2f}",
                )
            )

        # Gráfico comparativo financiero
        for widget in self.profit_plot_container.winfo_children():
            widget.destroy()
        plt.close("all")

        fig, ax = plt.subplots(figsize=(8, 3.6), dpi=100)
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#f9fafb")

        labels = ["Algoritmo A", "Algoritmo B", "Algoritmo C"]
        revenues = [res_a["revenue"], res_b["revenue"], res_c["revenue"]]
        expenses = [res_a["expenses"], res_b["expenses"], res_c["expenses"]]
        profits = [res_a["profit"], res_b["profit"], res_c["profit"]]

        x = [0, 1, 2]
        w = 0.25
        ax.bar([i - w for i in x], revenues, width=w, label="Ingresos", color="#3b82f6")
        ax.bar(x, expenses, width=w, label="Gastos Totales", color="#ef4444")
        ax.bar([i + w for i in x], profits, width=w, label="Beneficio Neto", color="#10b981")

        ax.axhline(0, color="#64748b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontweight="bold")
        ax.set_ylabel("Euros (€)", fontweight="bold", color=self.fg_muted)
        ax.set_title(f"Comparativa Económica por Algoritmo - {self.airline.name}", fontweight="bold", color=self.fg_dark)
        ax.legend()
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.profit_plot_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    # ---------------------------------------------------------
    # PESTAÑA PLOT / GRÁFICO Y RUTAS
    # ---------------------------------------------------------
    def _build_plot_tab(self):
        control_frame = tk.Frame(
            self.tab_plot, bg=self.card_bg, padx=15, pady=12,
            highlightbackground=self.border_color, highlightthickness=1
        )
        control_frame.pack(fill="x", pady=(0, 15))

        tk.Button(
            control_frame, text="⚡ Tráfico Programado", command=self._plot_flights,
            bg=self.accent_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12, pady=6
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            control_frame, text="📊 Comparativa A vs B vs C", command=self._plot_comparison,
            bg=self.success_color, fg="#ffffff", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12, pady=6
        ).pack(side="left", padx=(0, 18))

        tk.Label(
            control_frame, text="Avión:", font=("Segoe UI", 9, "bold"),
            bg=self.card_bg, fg=self.fg_muted
        ).pack(side="left", padx=(0, 4))

        self.var_route_ac = tk.StringVar()
        self.combo_route_ac = ttk.Combobox(control_frame, textvariable=self.var_route_ac, state="readonly", width=11)
        self.combo_route_ac.pack(side="left", padx=(0, 8))

        self.var_route_alg = tk.StringVar(value="Algoritmo C")
        self.combo_route_alg = ttk.Combobox(
            control_frame, textvariable=self.var_route_alg,
            values=["Algoritmo A", "Algoritmo B", "Algoritmo C"], state="readonly", width=12
        )
        self.combo_route_alg.pack(side="left", padx=(0, 8))

        tk.Button(
            control_frame, text="🗺 Ver Ruta", command=self._plot_aircraft_route,
            bg=self.card_bg, fg=self.fg_dark, font=("Segoe UI", 9, "bold"), relief="solid", bd=1, cursor="hand2", padx=12, pady=5
        ).pack(side="left")

        self.plot_container = tk.Frame(
            self.tab_plot, bg=self.card_bg,
            highlightbackground=self.border_color, highlightthickness=1
        )
        self.plot_container.pack(fill="both", expand=True)

    def _refresh_aircraft_selector(self):
        callsigns = [ac.callsign for ac in self.airline.fleet]
        self.combo_route_ac["values"] = callsigns
        if hasattr(self, "combo_pdf_ac"):
            self.combo_pdf_ac["values"] = callsigns

        if callsigns:
            if self.var_route_ac.get() not in callsigns:
                self.var_route_ac.set(callsigns[0])
            if hasattr(self, "var_pdf_ac") and self.var_pdf_ac.get() not in callsigns:
                self.var_pdf_ac.set(callsigns[0])
        else:
            self.var_route_ac.set("")
            if hasattr(self, "var_pdf_ac"):
                self.var_pdf_ac.set("")

    def _clear_plot(self):
        for widget in self.plot_container.winfo_children():
            widget.destroy()
        plt.close("all")

    def _render_figure(self, fig):
        for widget in self.plot_container.winfo_children():
            widget.destroy()
        plt.close("all")
        canvas = FigureCanvasTkAgg(fig, master=self.plot_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def _plot_flights(self):
        hours = list(range(24))
        flights_per_hour = CountFlightsPerHour(self.airline.operations)

        fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#f9fafb")

        ax.bar(hours, flights_per_hour, color="#2563eb", edgecolor="#1d4ed8", alpha=0.85)
        ax.set_xlabel("Hora del día", color=self.fg_muted, fontsize=10, fontweight="bold")
        ax.set_ylabel("Vuelos simultáneos en el aire", color=self.fg_muted, fontsize=10, fontweight="bold")
        ax.set_title(f"Tráfico Aéreo en Tiempo Real - {self.airline.name}", color=self.fg_dark, fontsize=12, pad=12, fontweight="bold")

        ax.tick_params(colors=self.fg_dark)
        for spine in ax.spines.values():
            spine.set_color(self.border_color)

        ax.set_xticks(hours)
        ax.set_xticklabels([f"{hour:02d}:00" for hour in hours], rotation=45)
        ax.grid(axis="y", linestyle="--", alpha=0.5, color="#e5e7eb")
        fig.tight_layout()

        self._render_figure(fig)

    def _plot_comparison(self):
        if not self.assigned_a and not self.unassigned_a:
            self.assigned_a, self.unassigned_a = AssignAircraftsA(self.airline)
        if not self.assigned_b and not self.unassigned_b:
            self.assigned_b, self.unassigned_b = AssignAircraftsB(self.airline)
        if not self.assigned_c and not self.unassigned_c:
            self.assigned_c, self.unassigned_c = AssignAircraftsC(self.airline)

        hours = list(range(24))
        flights_a = [flight for flight, _ in self.assigned_a]
        flights_b = [flight for flight, _ in self.assigned_b]
        flights_c = [flight for flight, _ in self.assigned_c]

        scheduled_counts = CountFlightsPerHour(self.airline.operations)
        alg_a_counts = CountFlightsPerHour(flights_a)
        alg_b_counts = CountFlightsPerHour(flights_b)
        alg_c_counts = CountFlightsPerHour(flights_c)

        width = 0.20
        fig, ax = plt.subplots(figsize=(8.5, 4), dpi=100)
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#f9fafb")

        ax.bar([h - 1.5 * width for h in hours], scheduled_counts, width=width, label="Programados", color="#94a3b8")
        ax.bar([h - 0.5 * width for h in hours], alg_a_counts, width=width, label="Algoritmo A", color="#2563eb")
        ax.bar([h + 0.5 * width for h in hours], alg_b_counts, width=width, label="Algoritmo B", color="#10b981")
        ax.bar([h + 1.5 * width for h in hours], alg_c_counts, width=width, label="Algoritmo C", color="#f59e0b")

        ax.set_xlabel("Hora del día", color=self.fg_muted, fontsize=10, fontweight="bold")
        ax.set_ylabel("Vuelos en el aire", color=self.fg_muted, fontsize=10, fontweight="bold")
        ax.set_title(
            f"Comparativa Programados vs. Algoritmos A, B y C - {self.airline.name}",
            color=self.fg_dark, fontsize=11, pad=12, fontweight="bold"
        )

        ax.tick_params(colors=self.fg_dark)
        for spine in ax.spines.values():
            spine.set_color(self.border_color)

        ax.set_xticks(hours)
        ax.set_xticklabels([f"{h:02d}:00" for h in hours], rotation=45)
        ax.legend()
        ax.grid(axis="y", linestyle="--", alpha=0.5, color="#e5e7eb")
        fig.tight_layout()

        self._render_figure(fig)

    def _plot_aircraft_route(self):
        callsign = self.var_route_ac.get().strip()
        if not callsign:
            messagebox.showwarning("Aviso", "Selecciona un avión de la flota primero.")
            return

        selected_ac = next((ac for ac in self.airline.fleet if ac.callsign == callsign), None)
        if selected_ac is None:
            messagebox.showerror("Error", f"No se encontró el avión '{callsign}'.")
            return

        alg_choice = self.var_route_alg.get()
        if alg_choice == "Algoritmo A":
            if not self.assigned_a and not self.unassigned_a:
                self.assigned_a, self.unassigned_a = AssignAircraftsA(self.airline)
            assigned_list = self.assigned_a
        elif alg_choice == "Algoritmo B":
            if not self.assigned_b and not self.unassigned_b:
                self.assigned_b, self.unassigned_b = AssignAircraftsB(self.airline)
            assigned_list = self.assigned_b
        else:
            if not self.assigned_c and not self.unassigned_c:
                self.assigned_c, self.unassigned_c = AssignAircraftsC(self.airline)
            assigned_list = self.assigned_c

        airport_coords = {ap.code: (ap.longitude, ap.latitude) for ap in self.airline.airports}
        ac_flights = [fl for fl, ac in assigned_list if ac.callsign == callsign]

        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=100)
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#f9fafb")

        for code, (lon, lat) in airport_coords.items():
            ax.scatter(lon, lat, color="#64748b", s=45, zorder=3)
            ax.text(lon + 0.4, lat + 0.4, code, fontsize=8, fontweight="bold", color=self.fg_dark)

        if selected_ac.location in airport_coords:
            init_lon, init_lat = airport_coords[selected_ac.location]
            ax.scatter(init_lon, init_lat, color="#f59e0b", s=130, zorder=4, label=f"Inicio ({selected_ac.location})")

        route_colors = ["#2563eb", "#10b981"]
        for idx, fl in enumerate(ac_flights):
            dep, arr = fl.DepartureAirport, fl.ArrivalAirport
            if dep in airport_coords and arr in airport_coords:
                x1, y1 = airport_coords[dep]
                x2, y2 = airport_coords[arr]
                color = route_colors[idx % len(route_colors)]
                ax.annotate(
                    "", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", color=color, lw=2.2, shrinkA=6, shrinkB=6),
                    zorder=5
                )
                mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
                delay_val = self._get_flight_delay(fl)
                delay_tag = f" (+{delay_val}m)" if delay_val > 0 else ""
                ax.text(
                    mid_x, mid_y + 0.5,
                    f"Tramo {idx + 1}: {fl.ID}{delay_tag}\n({fl.DepartureTime}-{fl.ArrivalTime})",
                    fontsize=8, color=color, fontweight="bold", ha="center",
                    bbox=dict(boxstyle="round,pad=0.2", facecolor="white", edgecolor=color, alpha=0.85)
                )

        subtitle = "Sin vuelos asignados (permanece en base)" if not ac_flights else (
            "Ruta: " + " -> ".join([ac_flights[0].DepartureAirport] + [f.ArrivalAirport for f in ac_flights])
        )
        ax.set_title(
            f"{self.airline.name} | Avión {selected_ac.callsign} ({selected_ac.type}) - {alg_choice}\n{subtitle}",
            color=self.fg_dark, fontsize=10, fontweight="bold"
        )
        ax.set_xlabel("Longitud", color=self.fg_muted, fontsize=9, fontweight="bold")
        ax.set_ylabel("Latitud", color=self.fg_muted, fontsize=9, fontweight="bold")
        ax.legend()
        ax.grid(True, linestyle="--", alpha=0.5, color="#e5e7eb")
        ax.margins(0.15)
        fig.tight_layout()

        self._render_figure(fig)

    def _on_closing(self):
        plt.close("all")
        self.quit()
        self.destroy()

if __name__ == "__main__":
    app = AirlineApp()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        pass
