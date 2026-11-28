"""Carreira > Diretor de equipe: reputação, metas da diretoria, histórico, vagas abertas, ofertas, candidaturas e acordo."""
import tkinter as tk
from tkinter import ttk, messagebox

from .. import gerencia, acoes
from . import win9x as w


def _nome_eq(st, cid, eid):
    return st["categorias"][cid]["equipes"][eid]["nome"]


def _nome_cat(st, cid):
    return st["categorias"][cid]["categoria"]["nome"]


class DialogoCarreira(w.Dialogo):
    def __init__(self, master, st):
        super().__init__(master, "Carreira de diretor de equipe", 860, 640)
        self.st = st
        u = st["usuario"]
        self.conta = gerencia.conta_da_equipe(st, u["categoria"], u["equipe"])
        w.Botao(self.rodape, "Fechar", self.cancelar, largura=10).pack(side="right")
        if not gerencia.ativo(st) or not self.conta:
            tk.Label(self.corpo, text="A carreira de diretor de equipe está desligada neste jogo (escolha ao criar o jogo ou a "
                                      "liga).", fg=w.CINZA_ESCURO).pack(anchor="w")
            return
        self.lbl_rep = w.BarraTitulo(self.corpo, "")
        self.lbl_rep.pack(fill="x")
        nb = ttk.Notebook(self.corpo)
        nb.pack(fill="both", expand=True, pady=(4, 0))
        self.aba_eq, self.aba_mer, self.aba_hist = tk.Frame(nb), tk.Frame(nb), tk.Frame(nb)
        nb.add(self.aba_eq, text="Minhas equipes")
        nb.add(self.aba_mer, text="Mercado de diretores de equipe")
        nb.add(self.aba_hist, text="Histórico")
        # minhas equipes
        fr, self.tv_eq = w.tabela(self.aba_eq, [("eq", "Equipe"), ("cat", "Categoria"), ("meta", "Meta"),
                                                ("pos", "Posição atual"), ("ruins", "Temporadas abaixo")], 8,
                                  {"eq": 220, "cat": 160, "meta": 70, "pos": 100, "ruins": 130}, estica={"eq"})
        fr.pack(fill="both", expand=True)
        tk.Label(self.aba_eq, text=f"A diretoria demite o diretor de equipe depois de {gerencia.TEMPORADAS_PARA_DEMISSAO} "
                                   f"temporadas seguidas bem abaixo da meta. Sem outra equipe, ele recomeça numa "
                                   f"categoria inferior.", fg=w.CINZA_ESCURO, wraplength=800,
                 justify="left").pack(anchor="w", pady=(4, 0))
        # mercado
        self.lbl_mer = tk.Label(self.aba_mer, text="", anchor="w", justify="left", wraplength=800, fg=w.AZUL)
        self.lbl_mer.pack(fill="x")
        fr2, self.tv_vagas = w.tabela(self.aba_mer, [("eq", "Equipe"), ("cat", "Categoria"), ("req", "Reputação exigida"),
                                                     ("sit", "Situação")], 10,
                                      {"eq": 220, "cat": 160, "req": 130, "sit": 260}, estica={"sit"})
        fr2.pack(fill="both", expand=True, pady=(4, 0))
        b = tk.Frame(self.aba_mer)
        b.pack(fill="x", pady=4)
        w.Botao(b, "Aceitar oferta...", self.aceitar, padx=8).pack(side="left")
        w.Botao(b, "Candidatar-se...", self.candidatar, padx=8).pack(side="left", padx=4)
        # histórico
        fr3, self.tv_hist = w.tabela(self.aba_hist, [("ano", "Ano"), ("eq", "Equipe"), ("cat", "Categoria"),
                                                     ("meta", "Meta"), ("pos", "Final"), ("rep", "Reputação")], 12,
                                     {"ano": 50, "eq": 220, "cat": 160, "meta": 60, "pos": 60, "rep": 90}, estica={"eq"})
        fr3.pack(fill="both", expand=True)
        self.atualizar()

    def atualizar(self):
        st = self.st
        d = gerencia.contas(st)[self.conta]
        rec = d["rec"]
        self.lbl_rep.definir(f"Diretor de equipe: {d['nome']}  ·  Reputação {rec['reputacao']:.0f}/100")
        self.tv_eq.delete(*self.tv_eq.get_children())
        for cid, eid in d["equipes"]:
            m = gerencia.meta(st, cid, eid) or {}
            pos = gerencia.posicao_atual(st, cid, eid)
            ruins = st["categorias"][cid]["equipes"][eid].get("diretoria", {}).get("ruins", 0)
            self.tv_eq.insert("", "end", values=(_nome_eq(st, cid, eid), _nome_cat(st, cid),
                                                 f"{m['meta']}º" if m else "-", f"{pos}º" if pos else "-", ruins))
        self.tv_hist.delete(*self.tv_hist.get_children())
        for h in reversed(rec.get("historico", [])):
            self.tv_hist.insert("", "end", values=(h["ano"], h["nome"], _nome_cat(st, h["categoria"]) if
                                                   h["categoria"] in st["categorias"] else h["categoria"],
                                                   f"{h['meta']}º", f"{h['posicao']}º", f"{h['reputacao']:.0f}"))
        acordo = gerencia.acordos(st, self.conta)
        if st["semana"] < gerencia.SEMANA_JANELA:
            txt = (f"A janela de transferências de diretores de equipe abre na semana {gerencia.SEMANA_JANELA}: as diretorias "
                   f"insatisfeitas abrem vagas, fazem ofertas e recebem candidaturas.")
        elif acordo:
            a = acordo[0]
            nome = _nome_eq(st, a["categoria"], a["equipe"])
            txt = f"Acordo: diretor de equipe da {nome} em {st['ano'] + 1}." if a.get("aprovado") else \
                f"Acordo: diretor de equipe da {nome} em {st['ano'] + 1} – aguardando aprovação do comissário."
        else:
            txt = "Vagas abertas para a próxima temporada. Oferta: aceite. Sem oferta: candidate-se (resposta na " \
                  "semana seguinte; vence a maior reputação)."
        self.lbl_mer.configure(text=txt)
        self.tv_vagas.delete(*self.tv_vagas.get_children())
        ofertas = {(o["categoria"], o["equipe"]) for o in gerencia.ofertas(st, self.conta)}
        cands = {(c["categoria"], c["equipe"]) for c in gerencia.candidaturas(st, self.conta)}
        self.vagas = gerencia.vagas(st) if st["semana"] >= gerencia.SEMANA_JANELA else []
        for i, v in enumerate(self.vagas):
            k = (v["categoria"], v["equipe"])
            sit = "OFERTA para você" if k in ofertas else "candidatura enviada" if k in cands else \
                "reputação suficiente" if rec["reputacao"] >= v["requisito"] else "reputação abaixo da exigida"
            self.tv_vagas.insert("", "end", iid=str(i), values=(_nome_eq(st, *k), _nome_cat(st, v["categoria"]),
                                                                f"{v['requisito']:.0f}", sit),
                                 tags=("oferta",) if k in ofertas else ())
        self.tv_vagas.tag_configure("oferta", foreground="#006000")

    def _sel(self):
        s = self.tv_vagas.selection()
        return self.vagas[int(s[0])] if s else None

    def _saida(self, cid):
        """Pergunta qual equipe deixar. Retorna (ok, sai)."""
        opcoes = gerencia.saidas_possiveis(self.st, self.conta, cid)
        if len(opcoes) == 1:
            sai = opcoes[0]
            if sai and not messagebox.askyesno("Carreira", f"Uma equipe por categoria: você deixa a "
                                                           f"{_nome_eq(self.st, *sai)}. Confirmar?", parent=self):
                return False, None
            return True, sai
        r = DialogoSaida(self, self.st, opcoes).modal()
        return (r is not None), (r or None) if r != "nenhuma" else None

    def _agir(self, acao):
        v = self._sel()
        if not v:
            return
        ok, sai = self._saida(v["categoria"])
        if not ok:
            return
        erro = acoes.executar(self.st, acao, categoria=v["categoria"], equipe=v["equipe"],
                              sai=list(sai) if sai else None)
        if erro:
            messagebox.showwarning("Carreira", erro, parent=self)
        self.atualizar()

    def aceitar(self):
        self._agir("aceitar_oferta_tecnico")

    def candidatar(self):
        self._agir("candidatar_tecnico")


class DialogoSaida(w.Dialogo):
    def __init__(self, master, st, opcoes):
        super().__init__(master, "Qual equipe deixar?", 460, 260)
        tk.Label(self.corpo, text="Ao assumir a vaga, você:").pack(anchor="w")
        self.v = tk.IntVar(value=0)
        self.opcoes = opcoes
        for i, o in enumerate(opcoes):
            txt = "fica com todas as suas equipes e soma esta" if o is None else \
                f"deixa a {st['categorias'][o[0]]['equipes'][o[1]]['nome']}"
            ttk.Radiobutton(self.corpo, text=txt, value=i, variable=self.v).pack(anchor="w", padx=12)
        w.Botao(self.rodape, "Cancelar", self.cancelar, largura=10).pack(side="right", padx=2)
        w.Botao(self.rodape, "OK", self._ok, largura=10).pack(side="right", padx=2)

    def _ok(self):
        o = self.opcoes[self.v.get()]
        self.resultado = "nenhuma" if o is None else o
        self.destroy()
