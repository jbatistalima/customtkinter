import customtkinter as ctk
from tkinter import ttk
from tkinter import messagebox
from app.views.pages.base_page import BasePage
from app.models.product import Product
from app.models.category import Category
from app.models.supplier import Supplier
from app.models.user import User
from app.utils.pdf_reports import gerar_relatorio_produtos


class ProductsPage(BasePage):
    def __init__(self, master, user: User, **kwargs):
        super().__init__(master, **kwargs)
        self.user = user
        self.editing_product_id = None  # Controla se está criando (None) ou editando (ID)
        
        label = ctk.CTkLabel(self, text="Gerenciar Produtos", font=("Arial", 18))
        label.pack(pady=8)    

        # Frame Formulário
        self.form_frame = ctk.CTkFrame(self)
        self.form_frame.pack(padx=10, pady=8, fill="x")

        self.entry_name = ctk.CTkEntry(self.form_frame, placeholder_text="Nome do produto")
        self.entry_name.pack(padx=10, pady=(5, 8), fill="x")

        self.entry_code = ctk.CTkEntry(self.form_frame, placeholder_text="Código (SKU)")
        self.entry_code.pack(padx=10, pady=5, fill="x")

        # Combobox de categoria
        self.category_options = [c.name for c in Category.select()]
        self.combo_category = ctk.CTkOptionMenu(
            self.form_frame, 
            fg_color=("#34648B", "teal"), 
            values=self.category_options or ["Nenhuma"]
        )
        self.combo_category.pack(padx=10, pady=5, fill="x")

        # Combobox de Fornecedor
        self.supplier_options = [supplier.name for supplier in Supplier.select()]
        self.combo_supplier = ctk.CTkOptionMenu(
            self.form_frame, 
            fg_color=("#34648B", "teal"), 
            values=self.supplier_options or ["Nenhum"]
        )
        self.combo_supplier.pack(padx=10, pady=5, fill="x")

        self.entry_description = ctk.CTkEntry(self.form_frame, placeholder_text="Descrição (opcional)")
        self.entry_description.pack(padx=10, pady=5, fill="x")

        self.entry_amount = ctk.CTkEntry(self.form_frame, placeholder_text="Quantidade")
        self.entry_amount.pack(padx=10, pady=5, fill="x")

        self.entry_purchase_price = ctk.CTkEntry(self.form_frame, placeholder_text="Preço de compra (unidade)")
        self.entry_purchase_price.pack(padx=10, pady=5, fill="x")

        self.entry_sale_price = ctk.CTkEntry(self.form_frame, placeholder_text="Preço de venda (unidade)")
        self.entry_sale_price.pack(padx=10, pady=5, fill="x")

        # Botão principal (alterna entre Adicionar e Salvar Alterações)
        self.btn_save = ctk.CTkButton(
            self.form_frame, 
            fg_color=("#34648B", "teal"), 
            text="Adicionar Produto", 
            command=self.save_product
        )
        self.btn_save.pack(padx=10, pady=5, fill="x")

        # Botão cancelar edição (fica oculto até o duplo clique)
        self.btn_cancel_edit = ctk.CTkButton(
            self.form_frame, 
            fg_color="#555555", 
            text="Cancelar Edição", 
            command=self.clear_form
        )

        btn_delete = ctk.CTkButton(
            self.form_frame, 
            text="Excluir", 
            width=60, 
            fg_color="#8f1309", 
            command=self.delete_selected
        )
        btn_delete.pack(padx=10, pady=5, fill="x")

        btn_pdf = ctk.CTkButton(
            self.form_frame, 
            fg_color=("#34648B", "teal"), 
            text="Gerar PDF", 
            width=60, 
            command=self.exportar_produtos_pdf
        )
        btn_pdf.pack(padx=10, pady=(5, 0), fill="x")

        style = ttk.Style()
        style.configure("Custom.Treeview", font=('Arial', 10), rowheight=33)
        style.configure("Treeview.Heading", font=('Arial', 12, 'bold')) 

        tree_frame = ctk.CTkFrame(self)
        tree_frame.pack(padx=10, pady=5, fill="x")

        # Tabela de produtos
        self.tree = ttk.Treeview(
            tree_frame, 
            columns=("codigo", "nome", "categoria", "fornecedor", "quantidade", "compra", "venda", "descricao", "usuario"), 
            show="headings", 
            style="Custom.Treeview"
        )

        scrollbar = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        scrollbar.pack(padx=10, side="bottom", fill="x")
        self.tree.configure(xscrollcommand=scrollbar.set)

        # Cabeçalho da lista
        self.tree.heading("codigo", text="Código", anchor="w")
        self.tree.heading("nome", text="Nome", anchor="w")
        self.tree.heading("categoria", text="Categoria", anchor="w")
        self.tree.heading("fornecedor", text="Fornecedor", anchor="w")
        self.tree.heading("quantidade", text="Qtd", anchor="w")
        self.tree.heading("compra", text="Compra", anchor="w")
        self.tree.heading("venda", text="Venda", anchor="w")
        self.tree.heading("descricao", text="Descrição", anchor="w")
        self.tree.heading("usuario", text="Usuário", anchor="w")

        # Colunas da lista
        self.tree.column("codigo", width=70, anchor="w")
        self.tree.column("nome", width=200, anchor="w")
        self.tree.column("categoria", width=150, anchor="w")
        self.tree.column("fornecedor", width=150, anchor="w")
        self.tree.column("quantidade", width=60, anchor="w")
        self.tree.column("compra", width=80, anchor="w")
        self.tree.column("venda", width=80, anchor="w")
        self.tree.column("descricao", width=300, anchor="w")
        self.tree.column("usuario", width=80, anchor="w")
        self.tree.pack(padx=10, pady=(0, 0), fill="both", expand=True)           
        
        # Evento de duplo clique na tabela
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.refresh_list()    

    def on_tree_double_click(self, event):
        selected_item = self.tree.selection()
        if not selected_item:
            return

        product_id = int(selected_item[0])

        try:
            product = Product.get_by_id(product_id)
        except Product.DoesNotExist:
            messagebox.showerror("ERRO", "Produto não encontrado no banco de dados.")
            return

        self.clear_form()

        # Preenche os campos
        self.entry_name.insert(0, product.name)
        self.entry_code.insert(0, product.code)
        
        if product.category:
            self.combo_category.set(product.category.name)
        if product.supplier:
            self.combo_supplier.set(product.supplier.name)
        if product.description:
            self.entry_description.insert(0, product.description)
            
        self.entry_amount.insert(0, str(product.amount))
        self.entry_purchase_price.insert(0, str(product.unity_purchase_price))
        self.entry_sale_price.insert(0, str(product.unity_sale_price))

        # Ativa o modo de edição
        self.editing_product_id = product.id
        self.btn_save.configure(text="Salvar Alterações", fg_color="#2e7d32")
        self.btn_cancel_edit.pack(padx=10, pady=5, fill="x", after=self.btn_save)

    def save_product(self):
        name = self.entry_name.get().strip()
        code = self.entry_code.get().strip()
        category_name = self.combo_category.get()
        supplier_name = self.combo_supplier.get()
        description = self.entry_description.get().strip()
        amount = self.entry_amount.get().strip()
        purchase_price = self.entry_purchase_price.get().replace(",", ".")
        sale_price = self.entry_sale_price.get().replace(",", ".")

        if not name or not code:
            messagebox.showwarning("ATENÇÃO", "É obrigatório o nome e código do produto")
            return

        # Verifica SKU duplicado ignorando o produto atual caso esteja em edição
        query = Product.select().where(Product.code == code)
        if self.editing_product_id is not None:
            query = query.where(Product.id != self.editing_product_id)

        if query.exists():
            messagebox.showerror("ERRO", "Já existe produto com esse código!")
            return

        category = None
        if category_name and category_name.lower() != "nenhuma":
            category = Category.get_or_none(Category.name == category_name)

        supplier = None
        if supplier_name and supplier_name.lower() != "nenhum":
            supplier = Supplier.get_or_none(Supplier.name == supplier_name)

        try:
            amount = int(amount or 0)
            purchase_price = float(purchase_price or 0.0)
            sale_price = float(sale_price or 0.0)
        except ValueError:
            messagebox.showerror("ERRO", "Quantidade e preço devem ser numéricos.")                      
            return

        if self.editing_product_id is not None:
            product = Product.get_by_id(self.editing_product_id)
            product.name = name
            product.code = code
            product.category = category
            product.supplier = supplier
            product.description = description or None
            product.amount = amount
            product.unity_purchase_price = purchase_price
            product.unity_sale_price = sale_price
            product.save()
            messagebox.showinfo("SUCESSO", "Produto atualizado!")
        else:
            Product.create(
                name=name, 
                code=code,
                category=category,
                supplier=supplier,
                description=description or None,
                amount=amount,
                unity_purchase_price=purchase_price,
                unity_sale_price=sale_price,
                submission_user=self.user
            )
            messagebox.showinfo("SUCESSO", "Produto cadastrado!")

        self.clear_form()
        self.refresh_list()


    def clear_form(self):
        self.entry_name.delete(0, "end")    
        self.entry_code.delete(0, "end") 
        self.combo_category.set(self.category_options[0] if self.category_options else "Nenhuma")
        self.combo_supplier.set(self.supplier_options[0] if self.supplier_options else "Nenhum")
        self.entry_description.delete(0, "end")
        self.entry_amount.delete(0, "end")
        self.entry_purchase_price.delete(0, "end")
        self.entry_sale_price.delete(0, "end")
        
        # Restaura o estado padrão do botão
        self.editing_product_id = None
        self.btn_save.configure(text="Adicionar Produto", fg_color=("#34648B", "teal"))
        self.btn_cancel_edit.pack_forget()


    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        products = Product.select().order_by(Product.submission_date.desc())
        for i, product in enumerate(products):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree.insert("", "end", iid=product.id, values=(
            product.code,
            product.name,
            product.category.name if product.category else "Nenhuma",
            product.supplier.name if product.supplier else "Nenhum",
            product.amount,
            f"R${product.unity_purchase_price:.2f}".replace(".", ","),
            f"R${product.unity_sale_price:.2f}".replace(".", ","),
            product.description or "", product.submission_user),
            text=product.name, tags=(tag,))
            self.tree.tag_configure("par", background="#979797")
            self.tree.tag_configure("impar", background="#808080")

    
    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um produto.")
            return
        product = Product.get_by_id(int(selected[0]))
        self.delete_product(product)


    def delete_product(self, product):
        confirm = messagebox.askyesno("Confirmar exclusão", f"Deseja excluir o produto {product.name}?")
        if confirm:
            # Se o produto excluído estava carregado no formulário de edição, limpa o formulário
            if self.editing_product_id == product.id:
                self.clear_form()
                product.delete_instance()
                self.refresh_list()


    def exportar_produtos_pdf(self):
        produtos = Product.select().order_by(Product.name)
        arquivo = gerar_relatorio_produtos(produtos)
        messagebox.showinfo("Sucesso", f"PDF gerado:\n{arquivo}")

