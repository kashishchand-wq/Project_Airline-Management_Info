import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from airline import (
    LoadAirlineFromFolder,
    LoadCosts,
    AssignAircraftsA,
    AssignAircraftsB,
    AssignAircraftsC,
    CalculateProfit,
    ExportAircraftPlanPDF,
    SaveEndOfDayAircrafts,
    CountFlightsPerHour,
    _normalize_assignments
)


class AirlineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Airline Fleet & Operations Management - Versión 3")
        self.root.geometry("1180x740")
        self.root.configure(bg="#f1f5f9")

        self.airline = None
        self.costs = LoadCosts("costs.txt")
        self.custom_fees = {}
        self.current_assignments = []
        self.current_unassigned = []
        self.current_algorithm = "Ninguno"

        self._build_ui()

        # Cargar carpeta OY por defecto si existe
        if os.path.isdir("OY"):
            self._load_airline("OY", "A")

    def _build_ui(self):
        # Barra superior de controles
        top_frame = tk.Frame(self.root, bg="#1e3a8a", pady=10, padx=12)
        top_frame.pack(fill=tk.X)

        tk.Label(
            top_frame,
            text="GESTIÓN DE AEROLÍNEA (V3)",
            fg="white",
            bg="#1e3a8a",
            font=("Arial", 13, "bold")
        ).pack(side=tk.LEFT, padx=(0, 15))

        tk.Button(
            top_frame, text="Cargar Carpeta...", command=self.select_folder,
            bg="#2563eb", fg="white", relief=tk.FLAT, padx=10, pady=4
        ).pack(side=tk.LEFT, padx=4)

        self.pos_var = tk.StringVar(value="A")
        tk.Label(top_frame, text="Posiciones:", fg="white", bg="#1e3a8a").pack(side=tk.LEFT, padx=(10, 2))
        ttk.Combobox(
            top_frame, textvariable=self.pos_var, values=["A", "B"], width=3, state="readonly"
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            top_frame, text="Algoritmo A", command=lambda: self.run_algorithm("A"),
            bg="#0f766e", fg="white", relief=tk.FLAT, padx=9, pady=4
        ).pack(side=tk.LEFT, padx=(12, 3))

        tk.Button(
            top_frame, text="Algoritmo B", command=lambda: self.run_algorithm("B"),
            bg="#0f766e", fg="white", relief=tk.FLAT, padx=9, pady=4
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            top_frame, text="Algoritmo C (Retrasos)", command=lambda: self.run_algorithm("C"),
            bg="#047857", fg="white", font=("Arial", 9, "bold"), relief=tk.FLAT, padx=10, pady=4
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            top_frame, text="Balance Económico (€)", command=self.show_economic_summary,
            bg="#d97706", fg="white", relief=tk.FLAT, padx=10, pady=4
        ).pack(side=tk.LEFT, padx=(12, 3))

        tk.Button(
            top_frame, text="Editar Costes", command=self.edit_costs_dialog,
            bg="#475569", fg="white", relief=tk.FLAT, padx=9, pady=4
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            top_frame, text="Exportar Plan PDF", command=self.export_pdf_dialog,
            bg="#b91c1c", fg="white", relief=tk.FLAT, padx=10, pady=4
        ).pack(side=tk.RIGHT, padx=4)

        # Barra de estado
        self.status_label = tk.Label(
            self.root,
            text="Listo. Carga una carpeta de aerolínea para empezar.",
            bg="#e2e8f0", fg="#1e293b", anchor="w", padx=12, pady=5, font=("Arial", 10)
        )
        self.status_label.pack(fill=tk.X)

        # Panel central dividido: Tabla izquierda / Gráfico y Resumen derecha
        main_pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg="#cbd5e1", sashwidth=5)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Izquierda: Tabla de asignaciones
        left_frame = tk.Frame(main_pane, bg="white")
        main_pane.add(left_frame, width=680)

        tk.Label(
            left_frame, text="Asignación de Vuelos y Horarios",
            bg="white", fg="#0f172a", font=("Arial", 11, "bold"), pady=6
        ).pack(anchor="w", padx=10)

        cols = ("Vuelo", "Ruta", "Prog.", "Real", "Retraso", "Pax", "Avión", "Modelo")
        self.tree = ttk.Treeview(left_frame, columns=cols, show="headings", height=22)
        widths = [70, 95, 95, 95, 65, 50, 85, 95]
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=(0, 10))

        # Derecha: Resumen económico + Gráfico
        right_frame = tk.Frame(main_pane, bg="white")
        main_pane.add(right_frame, width=460)

        self.summary_text = tk.Text(
            right_frame, height=11, bg="#f8fafc", fg="#0f172a",
            font=("Consolas", 10), relief=tk.FLAT, padx=10, pady=8
        )
        self.summary_text.pack(fill=tk.X, padx=10, pady=10)

        self.chart_frame = tk.Frame(right_frame, bg="white")
        self.chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    def select_folder(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta de la aerolínea (ej. OY o BA)")
        if folder:
            self._load_airline(folder, self.pos_var.get())

    def _load_airline(self, folder, variant):
        try:
            self.airline = LoadAirlineFromFolder(folder, position_variant=variant)
            self.custom_fees = {ap.code: ap.fee for ap in self.airline.airports}
            self.status_label.config(
                text=f"Aerolínea '{self.airline.name}' cargada | Flota: {len(self.airline.fleet)} aviones | "
                     f"Vuelos: {len(self.airline.operations)} | Aeropuertos: {len(self.airline.airports)}"
            )
            self.run_algorithm("C")
        except Exception as e:
            messagebox.showerror("Error al cargar", f"No se pudo cargar la carpeta:\n{e}")

    def run_algorithm(self, algo):
        if not self.airline:
            messagebox.showwarning("Aviso", "Primero carga una carpeta de aerolínea.")
            return

        # Recargar posiciones según variante A/B seleccionada
        folder_name = self.airline.name
        if os.path.isdir(folder_name):
            self.airline = LoadAirlineFromFolder(folder_name, position_variant=self.pos_var.get())

        if algo == "A":
            assigned, unassigned = AssignAircraftsA(self.airline)
            self.current_algorithm = "Algoritmo A"
        elif algo == "B":
            assigned, unassigned = AssignAircraftsB(self.airline)
            self.current_algorithm = "Algoritmo B"
        else:
            assigned, unassigned = AssignAircraftsC(self.airline)
            self.current_algorithm = "Algoritmo C (Retrasos)"

        self.current_assignments = _normalize_assignments(assigned)
        self.current_unassigned = unassigned

        self._refresh_table()
        self._refresh_summary()
        self._draw_hourly_chart()

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        for rec in self.current_assignments:
            fl = rec["flight"]
            ac = rec["aircraft"]
            delay_str = f"+{rec['delay']} min" if rec["delay"] > 0 else "0 min"
            self.tree.insert("", tk.END, values=(
                fl.ID,
                f"{fl.DepartureAirport} -> {fl.ArrivalAirport}",
                f"{fl.DepartureTime}-{fl.ArrivalTime}",
                f"{rec['new_dep']}-{rec['new_arr']}",
                delay_str,
                fl.Passangers,
                ac.callsign,
                ac.type
            ))

    def _refresh_summary(self):
        fin = CalculateProfit(self.airline, self.current_assignments, self.costs, self.custom_fees)
        delayed_count = sum(1 for r in self.current_assignments if r["delay"] > 0)

        text = (
            f"=== RESULTADOS: {self.current_algorithm} ===\n"
            f"Vuelos asignados:    {fin['flights_count']} / {len(self.airline.operations)}\n"
            f"Vuelos sin asignar:  {len(self.current_unassigned)}\n"
            f"Vuelos retrasados:   {delayed_count}\n"
            f"-----------------------------------------\n"
            f"Ingresos billetes:   {fin['revenue']:,.2f} €\n"
            f"Coste tripulación:  -{fin['salary_cost']:,.2f} €\n"
            f"Coste combustible:  -{fin['fuel_cost']:,.2f} €\n"
            f"Tasas aeropuerto:   -{fin['airport_fees']:,.2f} €\n"
            f"-----------------------------------------\n"
            f"BENEFICIO NETO:      {fin['net_profit']:,.2f} €\n"
        )
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert(tk.END, text)

    def _draw_hourly_chart(self):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        counts = CountFlightsPerHour(self.airline.operations)
        fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=95)
        ax.bar(range(24), counts, color="#2563eb", edgecolor="#1e3a8a")
        ax.set_title("Vuelos activos por hora del día", fontsize=10, fontweight="bold")
        ax.set_xlabel("Hora (0-23h)", fontsize=8)
        ax.set_ylabel("Nº Vuelos", fontsize=8)
        ax.set_xticks(range(0, 24, 3))
        ax.tick_params(labelsize=8)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        plt.close(fig)

    def show_economic_summary(self):
        if not self.airline:
            return
        a_asg, _ = AssignAircraftsA(self.airline)
        b_asg, _ = AssignAircraftsB(self.airline)
        c_asg, _ = AssignAircraftsC(self.airline)

        fa = CalculateProfit(self.airline, a_asg, self.costs, self.custom_fees)
        fb = CalculateProfit(self.airline, b_asg, self.costs, self.custom_fees)
        fc = CalculateProfit(self.airline, c_asg, self.costs, self.custom_fees)

        msg = (
            f"COMPARATIVA ECONÓMICA ({self.airline.name})\n\n"
            f"• Algoritmo A ({fa['flights_count']} vuelos):  {fa['net_profit']:,.2f} €\n"
            f"• Algoritmo B ({fb['flights_count']} vuelos):  {fb['net_profit']:,.2f} €\n"
            f"• Algoritmo C ({fc['flights_count']} vuelos):  {fc['net_profit']:,.2f} €\n"
        )
        messagebox.showinfo("Balance Económico Comparativo", msg)

    def edit_costs_dialog(self):
        ticket = simpledialog.askfloat("Editar Costes", "Precio del billete (€):", initialvalue=self.costs["TICKET"])
        if ticket is not None:
            self.costs["TICKET"] = ticket
        salary = simpledialog.askfloat("Editar Costes", "Salario tripulación por vuelo (€):", initialvalue=self.costs["SALARY"])
        if salary is not None:
            self.costs["SALARY"] = salary
        fuel = simpledialog.askfloat("Editar Costes", "Coste combustible por minuto (€):", initialvalue=self.costs["FUELPERMINUTE"])
        if fuel is not None:
            self.costs["FUELPERMINUTE"] = fuel

        if self.airline:
            self._refresh_summary()

    def export_pdf_dialog(self):
        if not self.airline or not self.current_assignments:
            messagebox.showwarning("Aviso", "Ejecuta primero un algoritmo con vuelos asignados.")
            return

        callsigns = sorted({r["aircraft"].callsign for r in self.current_assignments})
        chosen = simpledialog.askstring(
            "Exportar Plan PDF",
            f"Aviones con vuelos asignados:\n{', '.join(callsigns)}\n\nEscribe la matrícula (Callsign) del avión:",
            initialvalue=callsigns[0]
        )
        if not chosen:
            return

        chosen = chosen.strip().upper()
        pdf_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")],
            initialfile=f"Plan_{self.airline.name}_{chosen}.pdf"
        )
        if pdf_path:
            ok, msg = ExportAircraftPlanPDF(
                self.airline, chosen, self.current_assignments,
                self.current_algorithm, self.costs, self.custom_fees, pdf_path
            )
            if ok:
                messagebox.showinfo("PDF Exportado", msg)
            else:
                messagebox.showerror("Error PDF", msg)


if __name__ == "__main__":
    root = tk.Tk()
    app = AirlineApp(root)
    root.mainloop()