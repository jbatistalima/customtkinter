from app.views.pages.base_page import BasePage
import customtkinter as ctk
from tkinter import messagebox, ttk
from app.models.supplier import Supplier
from app.utils.pdf_reports import gerar_relatorio_fornecedores


class SuppliesPage(BasePage):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.editing_supplier_id = None  # Controla se está criando (None) ou editando (ID)

        self.label_title = ctk.CTkLabel(self, text="Fornecedores de produtos", font=("Arial", 18))
        self.label_title.pack(pady=10) 

        # Frame do formulário
        self.form_frame = ctk.CTkFrame(self)
        self.form_frame.pack(padx=10, pady=10, fill="x")

        self.entry_name = ctk.CTkEntry(self.form_frame, placeholder_text="Nome do fornecedor (obrigatório)")
        self.entry_name.pack(padx=10, pady=10, fill="x")

        self.entry_contact = ctk.CTkEntry(self.form_frame, placeholder_text="Contato do fornecedor (opcional)")
        self.entry_contact.pack(padx=10, pady=(10, 5), fill="x")

        self.entry_email = ctk.CTkEntry(self.form_frame, placeholder_text="Email do fornecedor (opcional)")
        self.entry_email.pack(padx=10, pady=10, fill="x")

        self.entry_description = ctk.CTkEntry(self.form_frame, placeholder_text="Descrição do fornecedor (opcional)")
        self.entry_description.pack(padx=10, pady=10, fill="x")

        # Botão excluir e gerar PDF lado a lado
        self.actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        self.actions_frame.pack(padx=10, pady=(5, 10), fill="x")
        # self.actions_frame.grid_columnconfigure(0, weight=1)
        # self.actions_frame.grid_columnconfigure(1, weight=1)
        # self.actions_frame.grid_columnconfigure(2, weight=1)

        self.actions_frame.grid_columnconfigure(
        (0, 1, 2), weight=1, uniform="equal")
        
        # Botão principal (alterna entre Adicionar e Salvar Alterações)
        self.btn_save = ctk.CTkButton(
            self.actions_frame, 
            fg_color=("#34648B", "teal"), 
            text="Adicionar Fornecedor", 
            command=self.save_supplier
        )
        self.btn_save.grid(row=0, column=0, padx=(0, 5), sticky="ew")  

        btn_pdf = ctk.CTkButton(
            self.actions_frame, 
            fg_color=("#B45309"), 
            text="Gerar PDF", 
            width=60, 
            command=self.gerar_pdf_fornecedores
        )
        btn_pdf.grid(row=0, column=1, padx=(0, 5), sticky="ew")

        btn_delete = ctk.CTkButton(
            self.actions_frame, 
            text="Excluir", 
            width=60, 
            fg_color="#8f1309", 
            command=self.delete_selected
        )
        btn_delete.grid(row=0, column=2, padx=(0, 5), sticky="ew") 

        # Botão cancelar edição (fica oculto até o duplo clique)
        self.btn_cancel_edit = ctk.CTkButton(
            self.form_frame, 
            fg_color="#777777", 
            text="Cancelar Edição", 
            command=self.clear_form
        )  
        

        style = ttk.Style()
        style.configure("Custom.Treeview", font=('Arial', 10), rowheight=35)
        style.configure("Treeview.Heading", font=('Arial', 12, 'bold')) 
        
        # Tabela de fornecedores
        self.tree = ttk.Treeview(self, columns=("nome", "contato", "email", "descricao"), show="headings", style="Custom.Treeview")
        self.tree.heading("nome", text="Nome", anchor="w")
        self.tree.heading("contato", text="Contato", anchor="w")
        self.tree.heading("email", text="Email", anchor="w")
        self.tree.heading("descricao", text="Descrição", anchor="w")
        
        self.tree.column("nome", width=150, anchor="w")
        self.tree.column("contato", width=100, anchor="w")
        self.tree.column("email", width=150, anchor="w")
        self.tree.column("descricao", width=200, anchor="w")
        
        self.tree.pack(padx=10, pady=5, fill="both", expand=True)

        # Vincula o duplo clique na tabela
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.refresh_list()

    def on_tree_double_click(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        supplier_id = int(selected[0])

        try:
            supplier = Supplier.get_by_id(supplier_id)
        except Supplier.DoesNotExist:
            messagebox.showerror("ERRO", "Fornecedor não encontrado no banco de dados.")
            return

        self.clear_form()

        # Preenche os campos (tratando valores None para não dar erro no insert)
        self.entry_name.insert(0, supplier.name)
        if supplier.contact:
            self.entry_contact.insert(0, supplier.contact)
        if supplier.email:
            self.entry_email.insert(0, supplier.email)
        if supplier.description:
            self.entry_description.insert(0, supplier.description)

        # Ativa o modo de edição
        self.editing_supplier_id = supplier.id
        self.label_title.configure(text="Editar Fornecedor")
        self.btn_save.configure(text="Salvar Alterações", fg_color="#2e7d32")
        self.btn_cancel_edit.pack(padx=10, pady=(0, 10), fill="x", after=self.actions_frame)  # Garante que o botão fique abaixo dos outros

    def save_supplier(self):
        name = self.entry_name.get().strip()
        contact = self.entry_contact.get().strip()
        email = self.entry_email.get().strip()
        description = self.entry_description.get().strip()

        if not name:
            messagebox.showwarning("ATENÇÃO", "Necessário nome do fornecedor!")
            return

        # Verifica duplicidade ignorando o próprio fornecedor caso esteja em edição
        query = Supplier.select().where(Supplier.name == name)
        if self.editing_supplier_id is not None:
            query = query.where(Supplier.id != self.editing_supplier_id)

        if query.exists():
            messagebox.showerror("ERRO", "Fornecedor já cadastrado!")
            return

        if self.editing_supplier_id is not None:
            supplier = Supplier.get_by_id(self.editing_supplier_id)
            supplier.name = name
            supplier.contact = contact or None
            supplier.email = email or None
            supplier.description = description or None
            supplier.save()
            messagebox.showinfo("SUCESSO", "Fornecedor atualizado com sucesso!")
        else:
            Supplier.create(
                name=name,
                contact=contact or None,
                email=email or None,
                description=description or None
            )
            messagebox.showinfo("SUCESSO", "Fornecedor cadastrado com sucesso!")

        self.clear_form()
        self.refresh_list()

    def clear_form(self):
        self.entry_name.delete(0, "end")    
        self.entry_contact.delete(0, "end")    
        self.entry_email.delete(0, "end")    
        self.entry_description.delete(0, "end") 

        # Restaura o estado padrão
        self.editing_supplier_id = None
        self.label_title.configure(text="Fornecedores de produtos")
        self.btn_save.configure(text="Adicionar Fornecedor", fg_color=("#34648B", "teal"))
        self.btn_cancel_edit.pack_forget()

    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)       
            
        suppliers = Supplier.select().order_by(Supplier.create_at.desc())
        
        for i, supplier in enumerate(suppliers):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree.insert(
                "", 
                "end", 
                iid=supplier.id, 
                values=(
                    supplier.name,
                    supplier.contact if supplier.contact else "",
                    supplier.email if supplier.email else "",
                    supplier.description if supplier.description else ""
                ), 
                tags=(tag,)
            )
            
        self.tree.tag_configure("par", background="#979797")
        self.tree.tag_configure("impar", background="#808080")
            
    def delete_selected(self):
        selected = self.tree.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione um fornecedor.")
            return
            
        supplier = Supplier.get_by_id(int(selected[0]))
        self.delete_supplier(supplier)    
        self.refresh_list()

    def delete_supplier(self, supplier):
        confirm = messagebox.askyesno("Confirmar exclusão", f"Deseja excluir o fornecedor {supplier.name}?")
        if confirm:
            # Limpa o formulário se o fornecedor excluído estava em edição
            if self.editing_supplier_id == supplier.id:
                self.clear_form()
                
            supplier.delete_instance()    

    def gerar_pdf_fornecedores(self):
        fornecedores = Supplier.select().order_by(Supplier.create_at.desc())
        if not fornecedores:
            messagebox.showwarning("Aviso", "Não há fornecedores cadastrados para gerar o relatório.")
            return
        nome_arquivo = gerar_relatorio_fornecedores(fornecedores)
        messagebox.showinfo("Sucesso", f"Relatório de fornecedores gerado com sucesso!\nArquivo: {nome_arquivo}")
