from datetime import datetime
import customtkinter as ctk
from app.views.pages.base_page import BasePage
from tkinter import messagebox, ttk
from app.models.product import Product
from app.models.movement import Movement
from app.models.user import User
from app.models.batch import Batch
from app.utils.pdf_reports import gerar_relatorio_movimentos, gerar_relatorio_validades


class StockPage(BasePage):
    def __init__(self, master, user: User, **kwargs):
        super().__init__(master, **kwargs)
        self.user = user

        self.label_title = ctk.CTkLabel(self, text="Controle de Estoque", font=("Arial", 18))
        self.label_title.pack(pady=10)

        # --- Formulário ---
        self.form_frame = ctk.CTkFrame(self)
        self.form_frame.pack(pady=10, padx=10, fill="x")

        # Combobox de Produto
        self.product_options = [p.name for p in Product.select()]
        self.combo_product = ctk.CTkOptionMenu(
            self.form_frame,
            fg_color=("#34648B", "teal"),
            values=self.product_options or ["Nenhum"]
        )
        self.combo_product.pack(pady=(10, 5), padx=10, fill="x")

        # Tipo de movimento (mostra/esconde Lote e Validade)
        self.combo_type = ctk.CTkOptionMenu(
            self.form_frame,
            fg_color=("#34648B", "teal"),
            values=["Entrada", "Saída"],
            command=self.toggle_batch_fields
        )
        self.combo_type.pack(pady=5, padx=10, fill="x")

        self.entry_amount = ctk.CTkEntry(self.form_frame, placeholder_text="Quantidade")
        self.entry_amount.pack(pady=5, padx=10, fill="x")

        # --- Frame exclusivo de Lote e Validade (aparece apenas na Entrada) ---
        self.batch_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        self.batch_frame.pack(pady=0, padx=10, fill="x")

        self.entry_batch = ctk.CTkEntry(self.batch_frame, placeholder_text="Número do Lote (Ex: LOTE-01)")
        self.entry_batch.pack(pady=5, fill="x")

        self.entry_expiration = ctk.CTkEntry(self.batch_frame, placeholder_text="Validade (DD/MM/AAAA)")
        self.entry_expiration.pack(pady=5, fill="x")
        # ----------------------------------------------------------------------

        self.entry_observation = ctk.CTkEntry(self.form_frame, placeholder_text="Observação (opcional)")
        self.entry_observation.pack(pady=5, padx=10, fill="x")


        # --- Frame dos botões de PDF lado a lado ---
        pdf_buttons_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        pdf_buttons_frame.pack(pady=(5, 10), padx=10, fill="x")
        
        pdf_buttons_frame.grid_columnconfigure(
        (0, 1, 2), weight=1, uniform="equal")
        
        # pdf_buttons_frame.grid_columnconfigure(0, weight=1)
        # pdf_buttons_frame.grid_columnconfigure(1, weight=1)
        # pdf_buttons_frame.grid_columnconfigure(2, weight=1)

        self.btn_add = ctk.CTkButton(
            pdf_buttons_frame,
            fg_color=("#34648B", "teal"),
            text="Registrar Movimento",
            command=self.add_movement
        )
        self.btn_add.grid(row=0, column=1, padx=(0, 5), sticky="ew")

        btn_pdf_mov = ctk.CTkButton(
            pdf_buttons_frame,
            fg_color=("#B45309"),
            text="PDF Movimentos",
            command=self.exportar_pdf
        )
        btn_pdf_mov.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        btn_pdf_val = ctk.CTkButton(
            pdf_buttons_frame,
            fg_color="#B45309",
            hover_color="#92400E",
            text="PDF Validades",
            command=self.exportar_pdf_validades
        )
        btn_pdf_val.grid(row=0, column=2, padx=(0, 5), sticky="ew")

        # --- Histórico ---
        style = ttk.Style()
        style.configure("Custom.Treeview", font=('Arial', 10), rowheight=35)
        style.configure("Treeview.Heading", foreground="#000000", font=('Arial', 12, 'bold'))

        self.tree = ttk.Treeview(
            self,
            columns=("produto", "acao", "qtde", "lote", "validade", "data", "obs", "usuario"),
            show="headings",
            style="Custom.Treeview"
        )
        self.tree.heading("produto", text="Produto", anchor="w")
        self.tree.heading("acao", text="Ação", anchor="w")
        self.tree.heading("qtde", text="Qtde", anchor="w")
        self.tree.heading("lote", text="Lote", anchor="w")
        self.tree.heading("validade", text="Validade", anchor="w")
        self.tree.heading("data", text="Data", anchor="w")
        self.tree.heading("obs", text="Obs", anchor="w")
        self.tree.heading("usuario", text="Usuário", anchor="w")

        self.tree.column("produto", width=110, anchor="w")
        self.tree.column("acao", width=55, anchor="w")
        self.tree.column("qtde", width=40, anchor="w")
        self.tree.column("lote", width=75, anchor="w")
        self.tree.column("validade", width=75, anchor="w")
        self.tree.column("data", width=105, anchor="w")
        self.tree.column("obs", width=130, anchor="w")
        self.tree.column("usuario", width=70, anchor="w")
        self.tree.pack(padx=15, pady=5, fill="both", expand=True)

        self.tree.tag_configure("par", background="#979797")
        self.tree.tag_configure("impar", background="#808080")

        self.refresh_list()

    def toggle_batch_fields(self, choice):
        """Mostra Lote e Validade apenas quando 'Entrada' está selecionado."""
        if choice.lower() == "entrada":
            self.batch_frame.pack(pady=0, padx=10, fill="x", before=self.entry_observation)
        else:
            self.batch_frame.pack_forget()

    def add_movement(self):
        product_name = self.combo_product.get()
        type_movement = self.combo_type.get().lower()
        amount_str = self.entry_amount.get().strip()
        observation = self.entry_observation.get().strip()

        if not product_name or product_name == "Nenhum":
            messagebox.showwarning("Atenção", "Selecione um produto!")
            return

        try:
            product = Product.get(Product.name == product_name)
        except Product.DoesNotExist:
            messagebox.showerror("Erro", "Produto inválido!")
            return

        try:
            amount = int(amount_str)
            if amount <= 0:
                messagebox.showerror("Erro", "A quantidade deve ser maior que zero!")
                return
        except ValueError:
            messagebox.showerror("Erro", "A quantidade de produto deve ser numérica!")
            return

        batch_code = None
        expiration_date = None

        if type_movement == "entrada":
            batch_code = self.entry_batch.get().strip()
            exp_str = self.entry_expiration.get().strip()

            if not batch_code or not exp_str:
                messagebox.showwarning("Atenção", "Informe o número do lote e a data de validade!")
                return

            try:
                expiration_date = datetime.strptime(exp_str, "%d/%m/%Y").date()
            except ValueError:
                messagebox.showerror("Erro", "Data de validade inválida! Use o formato DD/MM/AAAA.")
                return

        tipo_normalizado = "ENTRADA" if type_movement == "entrada" else "SAIDA"

        try:
            Movement.register(
                product=product,
                user=self.user,
                movement_type=tipo_normalizado,
                amount=amount,
                batch_code=batch_code,
                expiration_date=expiration_date,
                observation=observation
            )
            messagebox.showinfo("Sucesso", "Movimento registrado!")
            self.limpar_campos()
            self.refresh_list()
        except ValueError as e:
            messagebox.showerror("Erro", str(e))
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao registrar movimento: {e}")

    def limpar_campos(self):
        self.entry_amount.delete(0, "end")
        self.entry_batch.delete(0, "end")
        self.entry_expiration.delete(0, "end")
        self.entry_observation.delete(0, "end")

    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        movements = Movement.select().order_by(Movement.date.desc())

        for i, movement in enumerate(movements):
            tag = "par" if i % 2 == 0 else "impar"
            lote_str = movement.batch_code if movement.batch_code else "-"
            val_str = movement.expiration_date.strftime("%d/%m/%Y") if movement.expiration_date else "-"

            self.tree.insert(
                "",
                "end",
                iid=movement.id,
                values=(
                    movement.product.name,
                    movement.movement_type,
                    movement.amount,
                    lote_str,
                    val_str,
                    movement.date.strftime('%d/%m/%Y %H:%M'),
                    movement.observation or "",
                    movement.user.username
                ),
                tags=(tag,)
            )

    def exportar_pdf(self):
        movimentos = Movement.select().order_by(Movement.date.desc())
        arquivo = gerar_relatorio_movimentos(movimentos)
        messagebox.showinfo("Sucesso", f"PDF de Movimentos gerado:\n{arquivo}")


    def exportar_pdf_validades(self):
        lotes = list(
            Batch.select(Batch, Product)
            .join(Product)
            .where(Batch.current_amount > 0)
            .order_by(Batch.expiration_date.asc())
        )
        arquivo = gerar_relatorio_validades(lotes)
        messagebox.showinfo("Sucesso", f"PDF de Validades gerado:\n{arquivo}")
