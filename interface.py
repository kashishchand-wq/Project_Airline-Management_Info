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
    CountFlightsPerHour,
    FormatAssignments
)

# Variables globales de estado de la aplicación
current_airline = None
current_costs = LoadCosts("costs.txt")
custom_fees = {}
current_assignments = []
current_unassigned = []
current_algorithm = "Ninguno"


def load_airline_data(folder_path, variant):
    global current_airline, custom_fees
    try:
        current_airline = LoadAirlineFromFolder(folder_path, position_variant=variant)
        custom_fees = {}
        for ap in current_airline.airports:
            custom_fees[ap.code] = ap.fee

        status_label.config(
            text=f"Aerolínea '{current_airline.name}' cargada | Flota: {len(current_airline.fleet)} aviones | "
                 f"Vuelos: {len(current_airline.operations)} | Aeropuertos: {len(current_airline.airports)}"
        )
        run_algorithm_c()
    except Exception as error:
        messagebox.showerror("Error al cargar", f"No se pudo cargar la carpeta:\n{error}")


def select_folder():
    folder = filedialog.askdirectory(title="Selecciona la carpeta de la aerolínea (ej. OY o BA)")
    if folder:
        load_airline_data(folder, pos_var.get())


def execute_algorithm(algo_name):
    global current_airline, current_assignments, current_unassigned, current_algorithm

    if current_airline is None:
        messagebox.showwarning("Aviso", "Primero carga una carpeta de aerolínea.")
        return

    # Recargar posiciones iniciales según la opción A o B elegida
    folder_name = current_airline.name
    if os.path.isdir(folder_name):
        current_airline = LoadAirlineFromFolder(folder_name, position_variant=pos_var.get())

    if algo_name == "A":
        assigned, unassigned = AssignAircraftsA(current_airline)
        current_algorithm = "Algoritmo A"
    elif algo_name == "B":
        assigned, unassigned = AssignAircraftsB(current_airline)
        current_algorithm = "Algoritmo B"
    else:
        assigned, unassigned = AssignAircraftsC(current_airline)
        current_algorithm = "Algoritmo C (Retrasos)"

    current_assignments = FormatAssignments(assigned)
    current_unassigned = unassigned

    refresh_table()
    refresh_summary()
    draw_hourly_chart()


def run_algorithm_a():
    execute_algorithm("A")


def run_algorithm_b():
    execute_algorithm("B")


def run_algorithm_c():
    execute_algorithm("C")


def refresh_table():
    for row in tree.get_children():
        tree.delete(row)

    for rec in current_assignments:
        fl = rec["flight"]
        ac = rec["aircraft"]
        delay_str = f"+{rec['delay']} min" if rec["delay"] > 0 else "0 min"
        tree.insert("", tk.END, values=(
            fl.ID,
            f"{fl.DepartureAirport} -> {fl.ArrivalAirport}",
            f"{fl.DepartureTime}-{fl.ArrivalTime}",
            f"{rec['new_dep']}-{rec['new_arr']}",
            delay_str,
            fl.Passangers,
            ac.callsign,
            ac.type
        ))


def refresh_summary():
    fin = CalculateProfit(current_airline, current_assignments, current_costs, custom_fees)

    delayed_count = 0
    for rec in current_assignments:
        if rec["delay"] > 0:
            delayed_count += 1

    text = (
        f"=== RESULTADOS: {current_algorithm} ===\n"
        f"Vuelos asignados:    {fin['flights_count']} / {len(current_airline.operations)}\n"
        f"Vuelos sin asignar:  {len(current_unassigned)}\n"
        f"Vuelos retrasados:   {delayed_count}\n"
        f"-----------------------------------------\n"
        f"Ingresos billetes:   {fin['revenue']:,.2f} €\n"
        f"Coste tripulación:  -{fin['salary_cost']:,.2f} €\n"
        f"Coste combustible:  -{fin['fuel_cost']:,.2f} €\n"
        f"Tasas aeropuerto:   -{fin['airport_fees']:,.2f} €\n"
        f"-----------------------------------------\n"
        f"BENEFICIO NETO:      {fin['net_profit']:,.2f} €\n"
    )
    summary_text.delete("1.0", tk.END)
    summary_text.insert(tk.END, text)


def draw_hourly_chart():
    for widget in chart_frame.winfo_children():
        widget.destroy()

    counts = CountFlightsPerHour(current_airline.operations)
    fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=95)
    ax.bar(range(24), counts, color="#2563eb", edgecolor="#1e3a8a")
    ax.set_title("Vuelos activos por hora del día", fontsize=10, fontweight="bold")
    ax.set_xlabel("Hora (0-23h)", fontsize=8)
    ax.set_ylabel("Nº Vuelos", fontsize=8)
    ax.set_xticks(range(0, 24, 3))
    ax.tick_params(labelsize=8)
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=chart_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    plt.close(fig)


def show_economic_summary():
    if current_airline is None:
        return

    a_asg, _ = AssignAircraftsA(current_airline)
    b_asg, _ = AssignAircraftsB(current_airline)
    c_asg, _ = AssignAircraftsC(current_airline)

    fa = CalculateProfit(current_airline, a_asg, current_costs, custom_fees)
    fb = CalculateProfit(current_airline, b_asg, current_costs, custom_fees)
    fc = CalculateProfit(current_airline, c_asg, current_costs, custom_fees)

    msg = (
        f"COMPARATIVA ECONÓMICA ({current_airline.name})\n\n"
        f"• Algoritmo A ({fa['flights_count']} vuelos):  {fa['net_profit']:,.2f} €\n"
        f"• Algoritmo B ({fb['flights_count']} vuelos):  {fb['net_profit']:,.2f} €\n"
        f"• Algoritmo C ({fc['flights_count']} vuelos):  {fc['net_profit']:,.2f} €\n"
    )
    messagebox.showinfo("Balance Económico Comparativo", msg)


def edit_costs_dialog():
    ticket = simpledialog.askfloat("Editar Costes", "Precio del billete (€):", initialvalue=current_costs["TICKET"])
    if ticket is not None:
        current_costs["TICKET"] = ticket

    salary = simpledialog.askfloat("Editar Costes", "Salario tripulación por vuelo (€):", initialvalue=current_costs["SALARY"])
    if salary is not None:
        current_costs["SALARY"] = salary

    fuel = simpledialog.askfloat("Editar Costes", "Coste combustible por minuto (€):", initialvalue=current_costs["FUELPERMINUTE"])
    if fuel is not None:
        current_costs["FUELPERMINUTE"] = fuel

    if current_airline is not None:
        refresh_summary()


def export_pdf_dialog():
    if current_airline is None or len(current_assignments) == 0:
        messagebox.showwarning("Aviso", "Ejecuta primero un algoritmo con vuelos asignados.")
        return

    # Obtener lista sin repetir de matrículas con vuelos asignados
    callsigns = []
    for rec in current_assignments:
        cs = rec["aircraft"].callsign
        if cs not in callsigns:
            callsigns.append(cs)
    callsigns.sort()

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
        initialfile=f"Plan_{current_airline.name}_{chosen}.pdf"
    )
    if pdf_path:
        ok, msg = ExportAircraftPlanPDF(
            current_airline, chosen, current_assignments,
            current_algorithm, current_costs, custom_fees, pdf_path
        )
        if ok:
            messagebox.showinfo("PDF Exportado", msg)
        else:
            messagebox.showerror("Error PDF", msg)


# --- CONSTRUCCIÓN DE LA VENTANA PRINCIPAL ---
root = tk.Tk()
root.title("Airline Fleet & Operations Management - Versión 3")
root.geometry("1180x740")
root.configure(bg="#f1f5f9")

# Barra superior de controles
top_frame = tk.Frame(root, bg="#1e3a8a", pady=10, padx=12)
top_frame.pack(fill=tk.X)

tk.Label(
    top_frame, text="GESTIÓN DE AEROLÍNEA (V3)",
    fg="white", bg="#1e3a8a", font=("Arial", 13, "bold")
).pack(side=tk.LEFT, padx=(0, 15))

tk.Button(
    top_frame, text="Cargar Carpeta...", command=select_folder,
    bg="#2563eb", fg="white", relief=tk.FLAT, padx=10, pady=4
).pack(side=tk.LEFT, padx=4)

pos_var = tk.StringVar(value="A")
tk.Label(top_frame, text="Posiciones:", fg="white", bg="#1e3a8a").pack(side=tk.LEFT, padx=(10, 2))
ttk.Combobox(
    top_frame, textvariable=pos_var, values=["A", "B"], width=3, state="readonly"
).pack(side=tk.LEFT, padx=2)

tk.Button(
    top_frame, text="Algoritmo A", command=run_algorithm_a,
    bg="#0f766e", fg="white", relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=(12, 3))

tk.Button(
    top_frame, text="Algoritmo B", command=run_algorithm_b,
    bg="#0f766e", fg="white", relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=3)

tk.Button(
    top_frame, text="Algoritmo C (Retrasos)", command=run_algorithm_c,
    bg="#047857", fg="white", font=("Arial", 9, "bold"), relief=tk.FLAT, padx=10, pady=4
).pack(side=tk.LEFT, padx=3)

tk.Button(
    top_frame, text="Balance Económico (€)", command=show_economic_summary,
    bg="#d97706", fg="white", relief=tk.FLAT, padx=10, pady=4
).pack(side=tk.LEFT, padx=(12, 3))

tk.Button(
    top_frame, text="Editar Costes", command=edit_costs_dialog,
    bg="#475569", fg="white", relief=tk.FLAT, padx=9, pady=4
).pack(side=tk.LEFT, padx=3)

tk.Button(
    top_frame, text="Exportar Plan PDF", command=export_pdf_dialog,
    bg="#b91c1c", fg="white", relief=tk.FLAT, padx=10, pady=4
).pack(side=tk.RIGHT, padx=4)

# Barra de estado
status_label = tk.Label(
    root,
    text="Listo. Carga una carpeta de aerolínea para empezar.",
    bg="#e2e8f0", fg="#1e293b", anchor="w", padx=12, pady=5, font=("Arial", 10)
)
status_label.pack(fill=tk.X)

# Panel central dividido
main_pane = tk.PanedWindow(root, orient=tk.HORIZONTAL, bg="#cbd5e1", sashwidth=5)
main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

# Izquierda: Tabla de asignaciones
left_frame = tk.Frame(main_pane, bg="white")
main_pane.add(left_frame, width=680)

tk.Label(
    left_frame, text="Asignación de Vuelos y Horarios",
    bg="white", fg="#0f172a", font=("Arial", 11, "bold"), pady=6
).pack(anchor="w", padx=10)

cols = ("Vuelo", "Ruta", "Prog.", "Real", "Retraso", "Pax", "Avión", "Modelo")
tree = ttk.Treeview(left_frame, columns=cols, show="headings", height=22)
widths = [70, 95, 95, 95, 65, 50, 85, 95]
for i in range(len(cols)):
    tree.heading(cols[i], text=cols[i])
    tree.column(cols[i], width=widths[i], anchor="center")

scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=(0, 10))

# Derecha: Resumen económico + Gráfico
right_frame = tk.Frame(main_pane, bg="white")
main_pane.add(right_frame, width=460)

summary_text = tk.Text(
    right_frame, height=11, bg="#f8fafc", fg="#0f172a",
    font=("Consolas", 10), relief=tk.FLAT, padx=10, pady=8
)
summary_text.pack(fill=tk.X, padx=10, pady=10)

chart_frame = tk.Frame(right_frame, bg="white")
chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

# Cargar carpeta OY por defecto al arrancar
if os.path.isdir("OY"):
    load_airline_data("OY", "A")

root.mainloop()