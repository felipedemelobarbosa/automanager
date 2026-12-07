"""Comissário do multijogador: editor do jogo em andamento. Os formulários do editor da database sobre a categoria
como ela está agora (mais os resultados da temporada); 'Gravar no jogo' vale na hora, sem notícia para os
jogadores (eles recebem no próximo arquivo da liga)."""
import copy
import re
import tkinter as tk
from tkinter import ttk, messagebox

from .. import editor_liga
from . import win9x as w
from .editor_tela import ABAS, TIPO_ERRO, AbaCategoria, AbaEntidades, DialogoLista, Esquemas
from .formularios import F


class EsquemasLiga(Esquemas):
    """Os campos do editor da database, com duas diferenças: o ID de um registro existente não muda e a equipe
    mostra o caixa de agora em vez do caixa inicial."""

    def _id_unico(self, chave):
        base = super()._id_unico(chave)

        def valida(v, item):
            if item is not None and item.get("_orig") and v != item["_orig"]:
                return "com o jogo em andamento o ID não muda"
            return base(v, item)
        return valida

    def equipes_campos(self):
        out = []
        for c in super().equipes_campos():
            if c["c"] == ("caixa",):
                c = F(("financas", "caixa"), "Caixa atual (USD)", "real",
                      "Dinheiro da equipe agora. Vazio numa equipe nova = calculado pelo orçamento médio e pelos "
                      "recursos.")
            out.append(c)
        return out


class AbaLiga(AbaEntidades):
    def novo(self, base=None):
        if base is not None:                    # duplicado: é um registro novo, com ID próprio
            base = {k: v for k, v in base.items() if k != "_orig"}
        super().novo(base)

    def confirmar(self):
        super().confirmar()
        if self.atual is not None and self.atual < len(self.lista):
            x = self.lista[self.atual]
            if x.get("_orig") and x.get("id") != x["_orig"]:     # o formulário marca em vermelho; o ID fica
                x["id"] = self.id_carregado = x["_orig"]


class AbaResultados(tk.Frame):
    """Resultados da temporada: posição, pontos e situação de cada piloto; corrida cancelada (não conta)."""

    def __init__(self, master, editor):
        super().__init__(master, padx=4, pady=4)
        self.ed = editor
        tk.Label(self, text="Corrija posições, pontos e situação (ex.: penalidade). O campeonato é recalculado; o "
                            "dinheiro já pago (prêmios) não muda.", fg=w.CINZA_ESCURO, anchor="w",
                 justify="left").pack(fill="x")
        corpo = tk.Frame(self)
        corpo.pack(fill="both", expand=True, pady=4)
        esq = tk.Frame(corpo)
        esq.pack(side="left", fill="y")
        fr, self.tv_corr = w.tabela(esq, [("sem", "Sem."), ("nome", "Corrida")], 20, {"sem": 44, "nome": 200},
                                    estica={"nome"})
        fr.pack(fill="both", expand=True)
        self.tv_corr.bind("<<TreeviewSelect>>", lambda e: self._corrida())
        self.v_cancel = tk.BooleanVar()
        self.cb_cancel = ttk.Checkbutton(esq, text="Corrida cancelada (não conta)", variable=self.v_cancel,
                                         command=self._cancelar)
        self.cb_cancel.pack(anchor="w", pady=2)
        dir_ = tk.Frame(corpo)
        dir_.pack(side="left", fill="both", expand=True, padx=(8, 0))
        fr, self.tv = w.tabela(dir_, [("pos", "Pos."), ("piloto", "Piloto"), ("equipe", "Equipe"),
                                      ("pontos", "Pontos"), ("status", "Situação")], 18,
                               {"pos": 44, "piloto": 170, "equipe": 150, "pontos": 60, "status": 140},
                               estica={"piloto"})
        fr.pack(fill="both", expand=True)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self._linha())
        f = tk.Frame(dir_)
        f.pack(fill="x", pady=4)
        self.v = {k: tk.StringVar() for k in ("pos", "pontos", "status")}
        for i, (k, r, lg) in enumerate((("pos", "Posição", 5), ("pontos", "Pontos", 8), ("status", "Situação", 18))):
            tk.Label(f, text=r + ":").grid(row=0, column=2 * i, sticky="e", padx=(6, 2))
            ttk.Entry(f, textvariable=self.v[k], width=lg).grid(row=0, column=2 * i + 1, sticky="w")
        w.Botao(f, "Aplicar à linha", self._gravar_linha, padx=6).grid(row=0, column=6, padx=6)
        w.Botao(f, "Remover linha", self._remover_linha, padx=6).grid(row=0, column=7)
        self.atual = None

    @property
    def corridas(self):
        return self.ed.dados.setdefault("_resultados", [])

    def recarregar(self):
        self.tv_corr.delete(*self.tv_corr.get_children())
        for i, r in enumerate(self.corridas):
            self.tv_corr.insert("", "end", iid=str(i), values=(r.get("semana", ""), r.get("nome") or r.get("evento")),
                                tags=("cinza",) if r.get("cancelada") else ())
        self.atual = None
        self.tv.delete(*self.tv.get_children())
        filhos = self.tv_corr.get_children()
        if filhos:
            self.tv_corr.selection_set(filhos[0])
            self._corrida()

    def confirmar(self):
        pass                                    # cada mudança já vai para os dados

    def _reg(self):
        sel = self.tv_corr.selection()
        return self.corridas[int(sel[0])] if sel else None

    def _corrida(self):
        reg = self._reg()
        self.tv.delete(*self.tv.get_children())
        self.atual = None
        if not reg:
            return
        self.v_cancel.set(bool(reg.get("cancelada")))
        for i, l in enumerate(reg.get("resultado") or []):
            self.tv.insert("", "end", iid=str(i), values=(l.get("pos"), l.get("nome"), l.get("equipe_nome"),
                                                          l.get("pontos"), l.get("status")))

    def _cancelar(self):
        reg = self._reg()
        if reg is None:
            return
        if self.v_cancel.get():
            reg["cancelada"] = True
        else:
            reg.pop("cancelada", None)
        self.ed.modificado(True)

    def _linha(self):
        sel = self.tv.selection()
        reg = self._reg()
        if not sel or reg is None:
            return
        self.atual = int(sel[0])
        l = reg["resultado"][self.atual]
        for k in self.v:
            self.v[k].set("" if l.get(k) is None else str(l.get(k)))

    def _gravar_linha(self):
        reg = self._reg()
        if reg is None or self.atual is None:
            return
        l = reg["resultado"][self.atual]
        try:
            pos = int(self.v["pos"].get())
            pts = float(self.v["pontos"].get().replace(",", "."))
        except ValueError:
            messagebox.showwarning("Resultados", "Posição e pontos devem ser números.", parent=self)
            return
        l["pos"], l["pontos"] = pos, int(pts) if pts.is_integer() else pts
        l["status"] = self.v["status"].get().strip() or l.get("status")
        self.ed.modificado(True)
        self.tv.item(str(self.atual), values=(l["pos"], l.get("nome"), l.get("equipe_nome"), l["pontos"],
                                              l["status"]))

    def _remover_linha(self):
        reg = self._reg()
        if reg is None or self.atual is None:
            return
        l = reg["resultado"][self.atual]
        if messagebox.askyesno("Resultados", f"Tirar {l.get('nome')} do resultado desta corrida?", parent=self):
            del reg["resultado"][self.atual]
            self.ed.modificado(True)
            self._corrida()


class JanelaEditorLiga(w.Dialogo):
    """resultado = True se alguma mudança foi gravada no jogo."""

    def __init__(self, master, st):
        super().__init__(master, "Editor do jogo", 1200, 740)
        self.resizable(True, True)
        self.rodape.pack_forget()                  # rodapé antes do corpo: os botões não somem com a janela baixa
        self.rodape.pack(fill="x", side="bottom", before=self.corpo)
        self.st = st
        self.dados = None
        self.erros_por_item = {}
        self._mod = False
        self.gravou = False
        self.cids = list(st["categorias"])
        topo = tk.Frame(self.corpo)
        topo.pack(fill="x")
        tk.Label(topo, text="Categoria:").pack(side="left")
        self.cb = ttk.Combobox(topo, state="readonly", width=28,
                               values=[st["categorias"][c]["categoria"]["nome"] for c in self.cids])
        self.cb.pack(side="left", padx=4)
        self.cb.bind("<<ComboboxSelected>>", lambda e: self._trocar_categoria())
        self.lbl_mod = tk.Label(topo, text="", fg="#a00000")
        self.lbl_mod.pack(side="left", padx=8)
        tk.Label(self.corpo, text="Tudo o que o editor da database edita, no jogo como ele está agora, mais os "
                                  "resultados da temporada. 'Gravar no jogo' vale na hora e vai para os jogadores no "
                                  "próximo arquivo da liga, sem notícia. Os IDs não mudam. Excluir ou desativar uma "
                                  "equipe a encerra: pilotos, patrocinadores e peças ficam livres, sem multas, e o "
                                  "jogador dela sai da liga. Dinheiro já pago não é recalculado. Ordens que os "
                                  "jogadores mandarem com o arquivo antigo podem ser recusadas se a equipe deles "
                                  "mudou.", fg=w.CINZA_ESCURO, wraplength=1150, justify="left").pack(anchor="w",
                                                                                                    pady=(4, 4))
        self.esq = EsquemasLiga(self)
        self.nb = ttk.Notebook(self.corpo)
        self.nb.pack(fill="both", expand=True)
        self.aba_cat = AbaCategoria(self.nb, self)
        self.nb.add(self.aba_cat, text="Categoria")
        campos = {"pilotos": self.esq.pilotos(), "chassis": self.esq.chassis_campos(),
                  "motores": self.esq.motores_campos(), "equipes": self.esq.equipes_campos(),
                  "patrocinadores": self.esq.patrocinadores_campos(), "calendario": self.esq.calendario_campos()}
        self.abas = {}
        for chave, nome in ABAS:
            a = AbaLiga(self.nb, self, chave, campos[chave])
            self.nb.add(a, text=nome)
            self.abas[chave] = a
        self.aba_res = AbaResultados(self.nb, self)
        self.nb.add(self.aba_res, text="Resultados")
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self._trocou_aba())
        w.Botao(self.rodape, "Fechar", self.cancelar, largura=10).pack(side="right", padx=2)
        w.Botao(self.rodape, "Gravar no jogo", self.gravar, padx=8).pack(side="right", padx=2)
        w.Botao(self.rodape, "Validar", self.validar, padx=8).pack(side="left", padx=2)
        w.Botao(self.rodape, "Descartar mudanças", self._descartar, padx=8).pack(side="left", padx=2)
        cid0 = st["usuario"].get("categoria") if st["usuario"].get("categoria") in self.cids else self.cids[0]
        self.cb.current(self.cids.index(cid0))
        self.cid = None
        self._trocar_categoria()

    # ------------------------------------------------------------ interface usada pelas abas do editor
    def modificado(self, sim):
        self._mod = bool(sim) and self.dados is not None and editor_liga.mudou(self.st, self.cid, self.dados)
        self.lbl_mod.configure(text="mudanças não gravadas" if self._mod else "")

    def renomear_referencias(self, chave, antigo, novo):
        pass                                    # com o jogo em andamento os IDs não mudam

    # ------------------------------------------------------------ dados
    def _carregar(self):
        self.dados = editor_liga.exportar(self.st, self.cid)
        self.erros_por_item = {}
        self._aba_atual = None
        self.aba_cat.recarregar()
        for f in self.aba_cat.paineis + [self.aba_cat.f_pneus, self.aba_cat.f_clima, self.aba_cat.f_corrida,
                                         self.aba_cat.f_merc]:
            f.salvar()                          # os padrões que a aba preenche ao abrir não são mudanças
        self.dados["_base_categoria"] = copy.deepcopy(self.dados["categoria"])
        for a in self.abas.values():
            a.atual = None
            a.recarregar()
        self.aba_res.recarregar()
        self.modificado(False)

    def _descartar_ok(self):
        self.modificado(self._mod)
        return not self._mod or messagebox.askyesno("Editor do jogo", "Descartar as mudanças não gravadas?",
                                                    parent=self)

    def _trocar_categoria(self):
        novo = self.cids[self.cb.current()]
        if novo == self.cid:
            return
        if not self._descartar_ok():
            self.cb.current(self.cids.index(self.cid))
            return
        self.cid = novo
        self._carregar()

    def _descartar(self):
        if self._mod and self._descartar_ok():
            self._carregar()

    def confirmar_forms(self):
        if self.dados is None or not self.nb.select():
            return
        atual = self.nb.nametowidget(self.nb.select())
        if hasattr(atual, "confirmar"):
            atual.confirmar()

    def _trocou_aba(self):
        if self.dados is None or not self.nb.select():
            return
        anterior = getattr(self, "_aba_atual", None)
        if anterior is not None:
            anterior.confirmar()
        atual = self.nb.nametowidget(self.nb.select())
        self._aba_atual = atual
        if atual is self.aba_cat:
            self.aba_cat.recarregar()
        elif isinstance(atual, AbaEntidades):
            atual.recarregar(manter=True)

    # ------------------------------------------------------------ validar / gravar
    def _mostrar_erros(self, erros):
        self.erros_por_item = {}
        for e in erros:
            m = re.match(r"^(piloto|chassis|motor|equipe|patrocinador|calendário) ([^\s:]+)", e)
            if m:
                self.erros_por_item.setdefault((TIPO_ERRO[m.group(1)], m.group(2)), []).append(e)
        for a in self.abas.values():
            a.recarregar(manter=True)
        DialogoLista(self, "Validação", f"{len(erros)} problema(s). Clique duas vezes para ir ao registro:",
                     erros, ao_abrir=self._ir_para_erro).modal()

    def _ir_para_erro(self, texto):
        m = re.match(r"^(piloto|chassis|motor|equipe|patrocinador|calendário) ([^\s:]+)", texto)
        if m:
            aba = self.abas[TIPO_ERRO[m.group(1)]]
            self.nb.select(aba)
            aba.ir_para(m.group(2))
        elif texto.startswith("resultado"):
            self.nb.select(self.aba_res)
        else:
            self.nb.select(self.aba_cat)

    def validar(self):
        self.confirmar_forms()
        erros = editor_liga.validar(self.st, self.cid, self.dados)
        if erros:
            self._mostrar_erros(erros)
        else:
            messagebox.showinfo("Validação", "Nenhum problema encontrado.", parent=self)

    def gravar(self):
        self.confirmar_forms()
        if not editor_liga.mudou(self.st, self.cid, self.dados):
            messagebox.showinfo("Editor do jogo", "Nada mudou.", parent=self)
            return
        erros = editor_liga.validar(self.st, self.cid, self.dados)
        if erros:
            self._mostrar_erros(erros)
            return
        efeitos = editor_liga.efeitos(self.st, self.cid, self.dados)
        if efeitos:
            lista = "\n".join("• " + x for x in efeitos[:20]) + ("\n…" if len(efeitos) > 20 else "")
            if not messagebox.askyesno("Gravar no jogo", f"Ao gravar também acontece:\n\n{lista}\n\nGravar?",
                                       parent=self):
                return
        erros = editor_liga.aplicar(self.st, self.cid, self.dados)
        if erros:
            self._mostrar_erros(erros)
            return
        self.gravou = True
        self.resultado = True
        self._carregar()
        messagebox.showinfo("Editor do jogo", "Mudanças gravadas no jogo. Os jogadores as recebem no próximo arquivo "
                                              "da liga.", parent=self)

    def cancelar(self):
        self.confirmar_forms()
        if not self._descartar_ok():
            return
        self.resultado = self.gravou or None
        self.destroy()
