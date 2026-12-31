import customtkinter as ctk
import matplotlib.pyplot as plt
from tkinter import ttk
from datetime import datetime
from app.views.pages.base_page import BasePage
from app.models.product import Product
from app.models.category import Category
from app.models.supplier import Supplier
from app.models.movement import Movement
from app.models.batch import Batch
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class DashboardPage(BasePage):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

        label = ctk.CTkLabel(self, text="Dashboard do Sistema", font=("Arial", 18, "bold"))
        label.pack(pady=15)

        # ------ Estatísticas Rápidas --------
        self.stats_frame = ctk.CTkFrame(self)
        self.stats_frame.pack(pady=10, padx=10, fill="x")

        self.stats_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="equal")

        total_products = Product.select().count()
        total_categories = Category.select().count()
        total_suppliers = Supplier.select().count()
        total_value = sum(p.amount * p.unity_purchase_price for p in Product.select())

        # Busca lotes vencidos ou que vencem em até 30 dias
        self.expiring_batches = list(Batch.get_expiring_batches(days=31))
        alert_color = "#DC2626" if self.expiring_batches else "#16A34A"

        # -------- Cards ---------
        self._create_start_card(self.stats_frame, "Produtos", total_products, 0, "#2563EB")
        self._create_start_card(self.stats_frame, "Categorias", total_categories, 1, "#16A34A")
        self._create_start_card(self.stats_frame, "Fornecedores", total_suppliers, 2, "#EA580C")
        self._create_start_card(self.stats_frame, "Total do Estoque", f"R${total_value:.2f}", 3, "#7C3AED")
        self._create_start_card(self.stats_frame, "Alertas de Validade", len(self.expiring_batches), 4, alert_color)

        # ------ Gráfico --------
        self.chart_frame = ctk.CTkFrame(self)
        self.chart_frame.pack(pady=(10, 15), padx=10, fill="both", expand=True)

        self._create_stock_chart()

        # ------ Painel Inferior (Alertas de Validade + Últimos Movimentos) --------
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.pack(pady=10, padx=10, fill="both", expand=True)
        self.bottom_frame.grid_columnconfigure(0, weight=1)
        self.bottom_frame.grid_columnconfigure(1, weight=1)
        self.bottom_frame.grid_rowconfigure(0, weight=1)

        # Coluna 0: Lista de Alertas de Validade
        self.alerts_frame = ctk.CTkFrame(self.bottom_frame)
        self.alerts_frame.grid(row=0, column=0, padx=(0, 5), sticky="nsew")
        ctk.CTkLabel(self.alerts_frame, text="⚠️ Alertas de Validade (Próximos 30 dias)", font=("Arial", 14, "bold")).pack(pady=5)
        self._show_expiration_alerts()

        # Coluna 1: Lista de Últimos Movimentos
        self.movements_frame = ctk.CTkFrame(self.bottom_frame)
        self.movements_frame.grid(row=0, column=1, padx=(5, 0), sticky="nsew")
        ctk.CTkLabel(
            self.movements_frame,
            text="Últimos movimentos",
            font=("Arial", 14, "bold")
        ).pack(pady=5)
        self._show_last_movements()


    def _create_start_card(self, parent, title, value, column, color):
        frame = ctk.CTkFrame(parent, corner_radius=10, fg_color=color)
        frame.grid(row=0, column=column, padx=8, pady=8, sticky="ew")

        ctk.CTkLabel(frame, text=title, font=("Arial", 12, "bold"), text_color="#FFFFFF").pack(pady=(8, 2))
        ctk.CTkLabel(frame, text=str(value), font=("Arial", 15, "bold"), text_color="#FFFFFF").pack(pady=(2, 8))


    def _create_stock_chart(self):
        products = Product.select()
        labels = [p.name for p in products][:8]
        values = [p.amount for p in products][:8]

        if not products:
            ctk.CTkLabel(self.chart_frame, text="Sem dados de estoque para exibir!").pack(pady=20)
            return

        fig, ax = plt.subplots(figsize=(5, 2.8))
        ax.bar(labels, values, color="#399DAE")
        ax.set_title("Estoque por produto")
        ax.set_ylabel("Quantidades")
        plt.setp(ax.get_xticklabels(), rotation=15, ha="right")
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)


    def _show_expiration_alerts(self):
        if not self.expiring_batches:
            ctk.CTkLabel(
                self.alerts_frame,
                text="Nenhum produto vencido ou próximo do vencimento!",
                text_color="#16A34A",
                font=("Arial", 12, "bold")
            ).pack(pady=20)
            return

        style = ttk.Style()
        style.configure("Dash.Treeview", font=("Arial", 10), rowheight=28)
        style.configure("Dash.Treeview.Heading", font=("Arial", 10, "bold"))

        tree_alerts = ttk.Treeview(
            self.alerts_frame,
            columns=("status", "produto", "lote", "validade", "qtd"),
            show="headings",
            height=6,
            style="Dash.Treeview"
        )

        tree_alerts.heading("status", text="Status", anchor="w")
        tree_alerts.heading("produto", text="Produto", anchor="w")
        tree_alerts.heading("lote", text="Lote", anchor="w")
        tree_alerts.heading("validade", text="Validade", anchor="center")
        tree_alerts.heading("qtd", text="Qtd", anchor="center")

        tree_alerts.column("status", width=110, anchor="w")
        tree_alerts.column("produto", width=160, anchor="w")
        tree_alerts.column("lote", width=75, anchor="w")
        tree_alerts.column("validade", width=85, anchor="center")
        tree_alerts.column("qtd", width=45, anchor="center")

        # Cores por linha (Vencido = vermelho suave, Vencendo = âmbar suave)
        tree_alerts.tag_configure("vencido", background="#FCA5A5", foreground="#7F1D1D")
        tree_alerts.tag_configure("alerta", background="#FDE68A", foreground="#78350F")

        scrollbar = ttk.Scrollbar(self.alerts_frame, orient="vertical", command=tree_alerts.yview)
        tree_alerts.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y", pady=(0, 8), padx=(0, 5))
        tree_alerts.pack(fill="both", expand=True, padx=(8, 0), pady=(0, 8))

        today = datetime.now().date()

        for batch in self.expiring_batches:
            days_left = (batch.expiration_date - today).days

            if days_left < 0:
                status = f"VENCIDO ({abs(days_left)}d)"
                tag = "vencido"
            elif days_left == 0:
                status = "VENCE HOJE"
                tag = "vencido"
            else:
                status = f"Vence em {days_left}d"
                tag = "alerta"

            tree_alerts.insert(
                "",
                "end",
                values=(
                    status,
                    batch.product.name,
                    batch.batch_code,
                    batch.expiration_date.strftime("%d/%m/%Y"),
                    batch.current_amount
                ),
                tags=(tag,)
            )


    def _show_last_movements(self):
        last_movements = list(Movement.select().order_by(Movement.date.desc()).limit(15))

        if not last_movements:
            ctk.CTkLabel(self.movements_frame, text="Nenhum movimento registrado!").pack(pady=20)
            return

        tree_mov = ttk.Treeview(
            self.movements_frame,
            columns=("data", "tipo", "produto", "qtd"),
            show="headings",
            height=6,
            style="Dash.Treeview"
        )

        tree_mov.heading("data", text="Data", anchor="w")
        tree_mov.heading("tipo", text="Movimento", anchor="center")
        tree_mov.heading("produto", text="Produto", anchor="w")
        tree_mov.heading("qtd", text="Qtde", anchor="center")

        tree_mov.column("data", width=115, anchor="w")
        tree_mov.column("tipo", width=85, anchor="center")
        tree_mov.column("produto", width=180, anchor="w")
        tree_mov.column("qtd", width=55, anchor="center")

        tree_mov.tag_configure("par", background="#979797")
        tree_mov.tag_configure("impar", background="#808080")

        scrollbar = ttk.Scrollbar(self.movements_frame, orient="vertical", command=tree_mov.yview)
        tree_mov.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y", pady=(0, 8), padx=(0, 5))
        tree_mov.pack(fill="both", expand=True, padx=(8, 0), pady=(0, 8))

        for i, mov in enumerate(last_movements):
            tag = "par" if i % 2 == 0 else "impar"
            tree_mov.insert(
                "",
                "end",
                values=(
                    mov.date.strftime("%d/%m/%Y %H:%M"),
                    mov.movement_type.upper(),
                    mov.product.name,
                    mov.amount
                ),
                tags=(tag,)
            )
