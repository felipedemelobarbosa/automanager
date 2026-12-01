"""Editor > Países e bandeiras: lista de países, países extintos da Wikipedia, países criados e bandeiras."""
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from .. import paises, imagens
from . import win9x as w

TAMANHO_BANDEIRA = (
    "Bandeira: PNG, de preferência com 64 px de largura e a proporção da bandeira (ex.: 64×43 para 3:2, 64×32 "
    "para 2:1). O jogo guarda no máximo 64×64 e mostra pequena (cerca de 18×12 nas listas), então detalhes finos "
    "somem. Com a biblioteca Pillow instalada, qualquer tamanho e formato (PNG, JPG, GIF) é reduzido sozinho; sem "
    "ela, só PNG, que fica como está (use 64 px de largura).")
NOMES_TIPO = {"atual": "atual", "extinto": "extinto", "criado": "criado"}


def _tipo(nome):
    x = paises.info(nome)
    return x["tipo"] if x else "atual"


class DialogoPaises(w.Dialogo):
    def __init__(self, master):
        super().__init__(master, "Países e bandeiras", 980, 600)
        self.resizable(True, True)
        topo = tk.Frame(self.corpo)
        topo.pack(fill="x")
        tk.Label(topo, text="Buscar:").pack(side="left")
        self.v_busca = tk.StringVar()
        en = ttk.Entry(topo, textvariable=self.v_busca, width=24)
        en.pack(side="left", padx=4)
        en.bind("<KeyRelease>", lambda e: self.carregar())
        self.cb = ttk.Combobox(topo, state="readonly", width=24,
                               values=["Todos", "Atuais (lista do jogo)", "Extintos", "Criados", "Sem bandeira"])
        self.cb.current(0)
        self.cb.pack(side="left", padx=4)
        self.cb.bind("<<ComboboxSelected>>", lambda e: self.carregar())
        fr, self.tv = w.tabela(self.corpo, [("nome", "País (como na database)"), ("en", "Nome em inglês"),
                                            ("tipo", "Tipo"), ("per", "Período")], 16,
                               {"nome": 220, "en": 260, "tipo": 80, "per": 150}, estica={"en"}, cores=True)
        fr.pack(fill="both", expand=True, pady=4)
        tk.Label(self.corpo, text=TAMANHO_BANDEIRA, fg=w.CINZA_ESCURO, wraplength=940, justify="left",
                 anchor="w").pack(fill="x")
        b = tk.Frame(self.corpo)
        b.pack(fill="x", pady=(4, 0))
        for txt, cmd in (("Adicionar países extintos (Wikipedia)...", self.extintos),
                         ("Criar país...", self.criar), ("Editar...", self.editar),
                         ("Trocar bandeira...", self.trocar_bandeira),
                         ("Importar bandeiras de uma pasta...", self.importar_pasta), ("Remover", self.remover)):
            w.Botao(b, txt, cmd, padx=6).pack(side="left", padx=2)
        w.Botao(self.rodape, "Fechar", self.cancelar, largura=10).pack(side="right")
        self.carregar()

    def _sel(self):
        s = self.tv.selection()
        return s[0] if s else None

    def carregar(self):
        termo = paises._norm(self.v_busca.get())
        filtro = self.cb.current()
        self.tv.delete(*self.tv.get_children())
        for nome in sorted(paises.PT_PARA_EN, key=paises._norm):
            tipo = _tipo(nome)
            tem = bool(imagens.bandeira(nome))
            if termo and termo not in paises._norm(nome) and termo not in paises._norm(paises.PT_PARA_EN[nome]):
                continue
            if (filtro == 1 and tipo != "atual") or (filtro == 2 and tipo != "extinto") or \
                    (filtro == 3 and tipo != "criado") or (filtro == 4 and tem):
                continue
            x = paises.info(nome) or {}
            self.tv.insert("", "end", iid=nome, image=w.ficha(pais=nome, com_cor=False),
                           values=(nome, paises.PT_PARA_EN[nome], NOMES_TIPO[tipo], x.get("periodo", "")))

    def extintos(self):
        r = DialogoExtintos(self).modal()
        if r:
            self.carregar()

    def criar(self):
        if DialogoPais(self).modal():
            self.carregar()

    def editar(self):
        nome = self._sel()
        if not nome:
            return
        if _tipo(nome) == "atual":
            messagebox.showinfo("Países", "Países da lista do jogo não mudam de nome; a bandeira pode ser trocada.",
                                parent=self)
            return
        if DialogoPais(self, paises.info(nome)).modal():
            self.carregar()

    def trocar_bandeira(self):
        nome = self._sel()
        if not nome:
            return
        caminho = escolher_imagem(self)
        if not caminho:
            return
        erro = gravar_bandeira(nome, caminho)
        if erro:
            messagebox.showwarning("Bandeira", erro, parent=self)
        self.carregar()

    def importar_pasta(self):
        pasta = filedialog.askdirectory(parent=self, title="Pasta com as bandeiras (arquivo com o nome do país)")
        if not pasta:
            return
        feitos, sem_par = [], []
        for arq in sorted(os.listdir(pasta)):
            base, ext = os.path.splitext(arq)
            if ext.lower() not in imagens.EXTENSOES:
                continue
            pt = paises.em_portugues(base)
            if pt not in paises.PT_PARA_EN:
                sem_par.append(arq)
                continue
            erro = gravar_bandeira(pt, os.path.join(pasta, arq))
            (sem_par if erro else feitos).append(f"{arq}: {erro}" if erro else f"{arq} → {pt}")
        messagebox.showinfo("Bandeiras", f"{len(feitos)} bandeira(s) importada(s)."
                            + (f"\n\nSem país com esse nome (crie o país antes): {', '.join(sem_par[:15])}"
                               if sem_par else ""), parent=self)
        self.carregar()

    def remover(self):
        nome = self._sel()
        if not nome:
            return
        if not messagebox.askyesno("Países", f"Remover {nome} da lista de países?", parent=self):
            return
        erro = paises.remover(nome)
        if erro:
            messagebox.showwarning("Países", erro, parent=self)
        self.carregar()


def escolher_imagem(master):
    return filedialog.askopenfilename(parent=master, title="Imagem da bandeira",
                                      filetypes=[("Imagens", "*.png *.gif *.jpg *.jpeg"), ("Todos", "*.*")])


def tamanho_imagem(caminho):
    """(largura, altura) em pixels ou (None, None)."""
    try:
        if imagens.TEM_PILLOW:
            from PIL import Image
            with Image.open(caminho) as img:
                return img.size
        ph = tk.PhotoImage(file=caminho)
        return ph.width(), ph.height()
    except Exception:
        return None, None


def gravar_bandeira(nome, caminho):
    """Grava a bandeira do país a partir de um arquivo. Retorna None ou a mensagem de erro."""
    try:
        with open(caminho, "rb") as f:
            imagens.salvar_bytes(f.read(), f"bandeiras/{paises.chave(nome)}.png", imagens.LADO_BANDEIRA)
    except (OSError, ValueError) as e:
        return f"Não foi possível usar a imagem: {e}"
    return None


class DialogoPais(w.Dialogo):
    """Cria (ou edita) um país: nome, nome em inglês, período e bandeira de um arquivo."""

    def __init__(self, master, atual=None):
        super().__init__(master, "Editar país" if atual else "Criar país", 820, 400)
        self.atual = atual
        f = self.corpo
        campos = (("Nome (como na database):", "nome"), ("Nome em inglês (opcional):", "en"),
                  ("Período (opcional, ex.: 1945–1992):", "periodo"))
        self.v = {}
        for i, (rot, k) in enumerate(campos):
            tk.Label(f, text=rot).grid(row=i, column=0, sticky="w", pady=2)
            self.v[k] = tk.StringVar(value=(atual or {}).get(k, ""))
            ttk.Entry(f, textvariable=self.v[k], width=34).grid(row=i, column=1, sticky="w", padx=4)
        self.v_tipo = tk.StringVar(value=(atual or {}).get("tipo", "criado"))
        tf = tk.Frame(f)
        tf.grid(row=3, column=1, sticky="w")
        ttk.Radiobutton(tf, text="Criado (fictício)", value="criado", variable=self.v_tipo).pack(side="left")
        ttk.Radiobutton(tf, text="Extinto", value="extinto", variable=self.v_tipo).pack(side="left", padx=8)
        tk.Label(f, text="Tipo:").grid(row=3, column=0, sticky="w", pady=2)
        tk.Label(f, text="Bandeira:").grid(row=4, column=0, sticky="nw", pady=(8, 0))
        bf = tk.Frame(f)
        bf.grid(row=4, column=1, sticky="w", pady=(8, 0))
        self.prev = w.Imagem(bf, 96, 64, vazio="sem bandeira")
        self.prev.pack(side="left")
        w.Botao(bf, "Escolher arquivo...", self._arquivo, padx=6).pack(side="left", padx=8)
        self.lbl_arq = tk.Label(bf, text="", fg=w.AZUL, justify="left", wraplength=360)
        self.lbl_arq.pack(side="left")
        self.arquivo = None
        if atual:
            self.prev.definir(imagens.bandeira(atual["nome"]))
        tk.Label(f, text=TAMANHO_BANDEIRA, fg=w.CINZA_ESCURO, wraplength=780, justify="left").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
        w.Botao(self.rodape, "Cancelar", self.cancelar, largura=10).pack(side="right", padx=2)
        w.Botao(self.rodape, "Salvar", self._salvar, largura=10).pack(side="right", padx=2)

    def _arquivo(self):
        c = escolher_imagem(self)
        if not c:
            return
        self.arquivo = c
        lg, al = tamanho_imagem(c)
        if lg:
            f = min(1.0, imagens.LADO_BANDEIRA / max(lg, al))
            self.lbl_arq.configure(text=f"{os.path.basename(c)}: {lg}×{al} px – fica {round(lg * f)}×{round(al * f)} "
                                        f"px no jogo.")
        else:
            self.lbl_arq.configure(text=f"{os.path.basename(c)} (tamanho não identificado)")

    def _salvar(self):
        nome = self.v["nome"].get().strip()
        erro = paises.adicionar(nome, self.v["en"].get(), self.v_tipo.get(), self.v["periodo"].get(),
                                (self.atual or {}).get("bandeira_wiki", ""),
                                substituir=(self.atual or {}).get("nome"))
        if not erro and self.arquivo:
            erro = gravar_bandeira(nome, self.arquivo)
        if erro:
            messagebox.showwarning("País", erro, parent=self)
            return
        if not imagens.bandeira(nome):
            messagebox.showinfo("País", f"{nome} foi salvo sem bandeira (Trocar bandeira... para pôr uma).",
                                parent=self)
        self.resultado = nome
        self.destroy()


class DialogoExtintos(w.Dialogo):
    """Busca na Wikipedia a lista de estados extintos (com bandeira e anos) e acrescenta os escolhidos."""

    def __init__(self, master):
        super().__init__(master, "Países extintos – Wikipedia", 900, 620)
        self.resizable(True, True)
        self.lista = []
        topo = tk.Frame(self.corpo)
        topo.pack(fill="x")
        tk.Label(topo, text="Buscar:").pack(side="left")
        self.v_busca = tk.StringVar()
        en = ttk.Entry(topo, textvariable=self.v_busca, width=26)
        en.pack(side="left", padx=4)
        en.bind("<KeyRelease>", lambda e: self.mostrar())
        self.v_1900 = tk.BooleanVar(value=True)
        ttk.Checkbutton(topo, text="Só os que existiram depois de 1900", variable=self.v_1900,
                        command=self.mostrar).pack(side="left", padx=8)
        tk.Label(self.corpo, text="Fonte: Wikipedia (List of former sovereign states). Selecione um ou mais "
                                  "(Ctrl+clique). O nome no jogo pode ser mudado depois em Editar... (ex.: "
                                  "\"Socialist Federal Republic of Yugoslavia\" → \"Iugoslávia\").",
                 fg=w.CINZA_ESCURO, wraplength=860, justify="left").pack(anchor="w", pady=(4, 0))
        fr, self.tv = w.tabela(self.corpo, [("nome", "Estado"), ("per", "Período"), ("ja", "No jogo")], 16,
                               {"nome": 420, "per": 260, "ja": 80}, estica={"nome"})
        self.tv.configure(selectmode="extended")
        fr.pack(fill="both", expand=True, pady=4)
        self.lbl = tk.Label(self.corpo, text="", anchor="w", fg=w.AZUL)
        self.lbl.pack(fill="x")
        w.Botao(self.rodape, "Fechar", self.cancelar, largura=10).pack(side="right", padx=2)
        w.Botao(self.rodape, "Adicionar selecionados", self.adicionar, padx=8).pack(side="right", padx=2)
        self.after(100, self.buscar)

    def buscar(self):
        from ..editor import paises_wiki
        from ..editor.wikipedia import ErroImportacao
        self.lbl.configure(text="Buscando na Wikipedia...")
        self.config(cursor="watch")
        self.update()
        try:
            self.lista = paises_wiki.listar()
        except ErroImportacao as e:
            self.lbl.configure(text=str(e))
            return
        finally:
            self.config(cursor="")
        self.mostrar()

    def mostrar(self):
        termo = paises._norm(self.v_busca.get())
        self.tv.delete(*self.tv.get_children())
        n = 0
        for i, x in enumerate(self.lista):
            if self.v_1900.get() and (x["fim"] is None or x["fim"] < 1900):
                continue
            if termo and termo not in paises._norm(x["nome"]) and termo not in paises._norm(x["titulo"]):
                continue
            ja = "sim" if paises.em_portugues(x["nome"]) in paises.PT_PARA_EN or \
                paises.em_portugues(x["titulo"]) in paises.PT_PARA_EN else ""
            self.tv.insert("", "end", iid=str(i), values=(x["nome"], x["periodo"], ja))
            n += 1
        self.lbl.configure(text=f"{n} estado(s) na lista.")

    def adicionar(self):
        from ..editor import paises_wiki
        from ..editor.wikipedia import ErroImportacao
        sel = [self.lista[int(i)] for i in self.tv.selection()]
        if not sel:
            return
        feitos, avisos = [], []
        self.config(cursor="watch")
        try:
            for n, x in enumerate(sel, 1):
                self.lbl.configure(text=f"Adicionando {n}/{len(sel)}: {x['nome']}...")
                self.update()
                periodo = f"{x['inicio']}–{x['fim']}" if x["inicio"] and x["fim"] and x["inicio"] != x["fim"] else \
                    str(x["inicio"] or "")
                erro = paises.adicionar(x["nome"], x["titulo"], "extinto", periodo, x.get("bandeira") or "")
                if erro:
                    avisos.append(f"{x['nome']}: {erro}")
                    continue
                try:
                    if not paises_wiki.baixar_bandeira(x.get("bandeira"), x["nome"], x["titulo"]):
                        avisos.append(f"{x['nome']}: bandeira não encontrada")
                except (ErroImportacao, ValueError, OSError) as e:
                    avisos.append(f"{x['nome']}: bandeira – {e}")
                feitos.append(x["nome"])
        finally:
            self.config(cursor="")
        self.resultado = feitos
        self.mostrar()
        messagebox.showinfo("Países extintos", f"{len(feitos)} país(es) adicionado(s)."
                            + ("\n\n" + "\n".join(avisos[:12]) if avisos else ""), parent=self)
