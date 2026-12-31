from app.views.pages.base_page import BasePage
import customtkinter as ctk
from tkinter import messagebox, ttk
from app.models.category import Category
from app.utils.pdf_reports import gerar_relatorio_categorias


class CategoriesPage(BasePage):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.editing_category_id = None  # Controla se está criando (None) ou editando (ID)

        self.title_label = ctk.CTkLabel(self, text="Gerenciar Categorias", font=("Arial", 18))
        self.title_label.pack(pady=20)

        # Formulário para cadastrar/editar categoria
        self.form_frame = ctk.CTkFrame(self)
        self.form_frame.pack(padx=10, pady=10, fill="x")

        self.form_title = ctk.CTkLabel(self.form_frame, text="Cadastrar Nova Categoria", font=("Arial", 18, "bold"))
        self.form_title.pack(padx=(10, 350), pady=10)
        
        self.entry_name = ctk.CTkEntry(self.form_frame, placeholder_text="Nome da categoria")
        self.entry_name.pack(padx=10, pady=(0, 5), fill="x")

        self.entry_description = ctk.CTkEntry(self.form_frame, placeholder_text="Descrição (opcional)")
        self.entry_description.pack(padx=10, pady=5, fill="x")

        # Botões lado a lado
        actions_frame = ctk.CTkFrame(self.form_frame, fg_color="transparent")
        actions_frame.pack(padx=10, pady=(5, 10), fill="x")
        actions_frame.grid_columnconfigure(0, weight=1)
        actions_frame.grid_columnconfigure(1, weight=1)
        actions_frame.grid_columnconfigure(2, weight=1)
        
        # Botão principal (alterna entre Adicionar e Salvar Alterações)
        self.btn_save = ctk.CTkButton(
            actions_frame, 
            fg_color=("#34648B", "teal"), 
            text="Adicionar categoria", 
            command=self.save_category
        )   
        self.btn_save.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        # Botão cancelar edição (fica oculto até o duplo clique)
        self.btn_cancel_edit = ctk.CTkButton(
            actions_frame, 
            fg_color="#777777", 
            text="Cancelar Edição", 
            command=self.clear_form
        )

        btn_pdf = ctk.CTkButton(
            actions_frame, 
            fg_color=("#B45309"), 
            text="Gerar PDF", 
            width=60, 
            command=self.gerar_pdf_categorias
        )
        btn_pdf.grid(row=0, column=1, padx=5, sticky="ew")

        btn_delete = ctk.CTkButton(
            actions_frame, 
            text="Excluir", 
            width=60, 
            fg_color="#8f1309", 
            command=self.delete_selected
        )
        btn_delete.grid(row=0, column=2, padx=(5, 0), sticky="ew")   
        

        # Estilo da tabela
        style = ttk.Style()
        style.configure("Custom.Treeview", font=('Arial', 10), rowheight=35)
        style.configure("Treeview.Heading", foreground="#000000", font=('Arial', 12, 'bold')) 
        
        # Tabela de categorias
        self.tree = ttk.Treeview(self, columns=("categoria", "descricao"), show="headings", style="Custom.Treeview")
        self.tree.heading("categoria", text="Categoria", anchor="w")
        self.tree.heading("descricao", text="Descrição", anchor="w")
                
        self.tree.column("categoria", width=150, anchor="w")
        self.tree.column("descricao", width=300, anchor="w")
        
        self.tree.pack(padx=15, pady=5, fill="both", expand=True)

        # Vincula o duplo clique na tabela
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.refresh_list() 


    def on_tree_double_click(self, event):
        selected = self.tree.selection()
        if not selected:
            return

        category_id = int(selected[0])

        try:
            category = Category.get_by_id(category_id)
        except Category.DoesNotExist:
            messagebox.showerror("ERRO", "Categoria não encontrada no banco de dados.")
            return

        self.clear_form()

        # Preenche os campos
        self.entry_name.insert(0, category.name)
        if category.description:
            self.entry_description.insert(0, category.description)

        # Ativa o modo de edição
        self.editing_category_id = category.id
        self.form_title.configure(text="Editar Categoria")
        self.btn_save.configure(text="Salvar Alterações", fg_color="#2e7d32")
        self.btn_cancel_edit.grid(row=1, column=0, columnspan=3, pady=(8, 0), sticky="ew")


    def save_category(self):
        name = self.entry_name.get().strip()
        description = self.entry_description.get().strip()

        if not name:
            messagebox.showwarning("ATENÇÃO", "É obrigatório o nome da categoria")
            return
       
        # Verifica duplicidade ignorando a própria categoria caso esteja em edição
        query = Category.select().where(Category.name == name)
        if self.editing_category_id is not None:
            query = query.where(Category.id != self.editing_category_id)

        if query.exists():
            messagebox.showerror("ERRO", "Categoria já existe no cadastro!")
            return

        if self.editing_category_id is not None:
            category = Category.get_by_id(self.editing_category_id)
            category.name = name
            category.description = description or None
            category.save()
            messagebox.showinfo("SUCESSO", "Categoria atualizada com sucesso!")
        else:
            Category.create(name=name, description=description or None)
            messagebox.showinfo("SUCESSO", "Categoria cadastrada com sucesso!")

        self.clear_form()
        self.refresh_list()


    def clear_form(self):
        self.entry_name.delete(0, "end")
        self.entry_description.delete(0, "end")

        # Restaura o estado padrão
        self.editing_category_id = None
        self.form_title.configure(text="Cadastrar Nova Categoria")
        self.btn_save.configure(text="Adicionar categoria", fg_color=("#34648B", "teal"))
        self.btn_cancel_edit.grid_forget()


    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        categories = Category.select().order_by(Category.create_at.desc())
        
        for i, category in enumerate(categories):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree.insert(
                "", 
                "end", 
                iid=category.id, 
                values=(
                    category.name,
                    category.description if category.description else ""
                ),
                text=category.name, 
                tags=(tag,)
            )
            
        self.tree.tag_configure("par", background="#979797")
        self.tree.tag_configure("impar", background="#808080") 


    def delete_selected(self):
        selected = self.tree.selection()
        
        if not selected:
            messagebox.showwarning("Aviso", "Selecione uma categoria.")
            return
            
        category = Category.get_by_id(int(selected[0]))
        self.delete_category(category) 


    def delete_category(self, category):
        confirm = messagebox.askyesno("Confirmar exclusão", f"Deseja excluir a categoria {category.name}?")
        if confirm:
            # Limpa o formulário se a categoria excluída estava em edição
            if self.editing_category_id == category.id:
                self.clear_form()
                
            category.delete_instance()
            self.refresh_list()

        
    def gerar_pdf_categorias(self):
        categorias = Category.select().order_by(Category.create_at.desc())
        if not categorias:
            messagebox.showwarning("Aviso", "Não há categorias cadastradas para gerar o relatório.")
            return
        nome_arquivo = gerar_relatorio_categorias(categorias)
        messagebox.showinfo("Sucesso", f"Relatório de categorias gerado com sucesso!\nArquivo: {nome_arquivo}")

    
