from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score


TRADUCAO_CATEGORIAS = {
    "historic_number_one": "Nº 1 Histórico (#1) [historic_number_one]",
    "top_ten_smash": "Sucesso Top 10 (#2 a #10) [top_ten_smash]",
    "top_forty_hit": "Hit Top 40 (#11 a #40) [top_forty_hit]",
    "hot_100_entry": "Entrada na Hot 100 (#41 a #100) [hot_100_entry]",
}

TRADUCAO_EPOCAS = {
    "golden_rock_soul_era": "Era de Ouro do Rock & Soul (1958–1979)",
    "mtv_synth_pop_boom": "Era MTV & Synth-Pop (1980–1999)",
    "digital_streaming_explosion": "Explosão Digital & Streaming (2000–2014)",
    "hyper_streaming_short_form_era": "Hiper-Streaming & Vídeos Curtos (2015+)",
}


def localizar_caminhos():
    """Localiza os arquivos do projeto a partir da pasta do script ou diretório atual."""
    base_script = Path(__file__).resolve().parent
    raizes = [base_script, base_script.parent, Path.cwd(), Path.cwd().parent]

    caminho_modelo = None
    caminho_tratado = None
    caminho_original = None

    nomes_original = [
        "billboard_hot_100_spotify_audio_features_enriched.csv",
        "billboard_hot_100_spotify_audio_features_enriched (1).csv",
    ]

    for raiz in raizes:
        for cand_mod in [
            raiz / "notebooks" / "modelo_random_forest_billboard.pkl",
            raiz / "modelo_random_forest_billboard.pkl",
        ]:
            if cand_mod.is_file() and caminho_modelo is None:
                caminho_modelo = cand_mod.resolve()

        for cand_trat in [
            raiz / "notebooks" / "billboard_hot_100_tratado.csv",
            raiz / "billboard_hot_100_tratado.csv",
        ]:
            if cand_trat.is_file() and caminho_tratado is None:
                caminho_tratado = cand_trat.resolve()

        pasta_dados = raiz / "dados"
        if pasta_dados.is_dir() and caminho_original is None:
            for nome in nomes_original:
                cand_orig = pasta_dados / nome
                if cand_orig.is_file():
                    caminho_original = cand_orig.resolve()
                    break

    if caminho_original is None:
        raise FileNotFoundError("Arquivo CSV original não encontrado na pasta 'dados/'.")
    if caminho_tratado is None:
        raise FileNotFoundError("Arquivo 'billboard_hot_100_tratado.csv' não encontrado em 'notebooks/'.")

    if caminho_modelo is None:
        caminho_modelo = caminho_tratado.parent / "modelo_random_forest_billboard.pkl"

    return caminho_modelo, caminho_tratado, caminho_original


def carregar_ou_exportar_modelo(caminho_modelo: Path, caminho_tratado: Path):
    """Carrega o modelo exportado (.pkl) ou treina e exporta automaticamente caso ainda não exista."""
    if caminho_modelo.is_file():
        return joblib.load(caminho_modelo)

    df = pd.read_csv(caminho_tratado)
    colunas_alvo = [
        "chart_success_tier_historic_number_one",
        "chart_success_tier_hot_100_entry",
        "chart_success_tier_top_forty_hit",
        "chart_success_tier_top_ten_smash",
    ]
    df["alvo"] = df[colunas_alvo].idxmax(axis=1).str.replace("chart_success_tier_", "", regex=False)

    colunas_numericas = [
        "spotify_track_duration_ms",
        "danceability",
        "energy",
        "key",
        "loudness",
        "mode",
        "speechiness",
        "acousticness",
        "instrumentalness",
        "liveness",
        "valence",
        "tempo",
        "time_signature",
        "spotify_track_popularity",
    ]
    colunas_categoricas_originais = ["spotify_track_explicit", "musical_era"]
    colunas_one_hot = [
        "spotify_track_explicit_False",
        "spotify_track_explicit_True",
        "musical_era_digital_streaming_explosion",
        "musical_era_golden_rock_soul_era",
        "musical_era_hyper_streaming_short_form_era",
        "musical_era_mtv_synth_pop_boom",
    ]
    colunas_features = colunas_numericas + colunas_one_hot

    dados = df[colunas_features + ["alvo"]].dropna().reset_index(drop=True)
    X = dados[colunas_features]
    y = dados["alvo"]

    X_treino, X_validacao, y_treino, y_validacao = train_test_split(
        X, y, test_size=0.30, random_state=42, stratify=y
    )

    modelo = RandomForestClassifier(
        n_estimators=50, random_state=42, class_weight="balanced", n_jobs=1
    )
    modelo.fit(X_treino, y_treino)
    acuracia = accuracy_score(y_validacao, modelo.predict(X_validacao))

    artefato = {
        "modelo": modelo,
        "colunas_features": colunas_features,
        "colunas_numericas": colunas_numericas,
        "colunas_categoricas_originais": colunas_categoricas_originais,
        "classes": list(modelo.classes_),
        "acuracia_validacao": float(acuracia),
        "importancias": dict(zip(colunas_features, modelo.feature_importances_)),
    }
    joblib.dump(artefato, caminho_modelo)
    return artefato


class SistemaBillboardApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Billboard Hot 100 — Classificador Random Forest")
        self.root.geometry("1120x740")
        self.root.minsize(980, 660)

        self._configurar_estilo()

        # Carregar modelo exportado e dataset original
        self.caminho_modelo, self.caminho_tratado, self.caminho_original = localizar_caminhos()
        self.artefato = carregar_ou_exportar_modelo(self.caminho_modelo, self.caminho_tratado)

        self.modelo = self.artefato["modelo"]
        self.colunas_features = self.artefato["colunas_features"]
        self.colunas_numericas = self.artefato["colunas_numericas"]
        self.colunas_categoricas = self.artefato["colunas_categoricas_originais"]
        self.classes = self.artefato["classes"]
        self.acuracia = self.artefato.get("acuracia_validacao", 0.0)

        df_bruto = pd.read_csv(self.caminho_original)
        colunas_obrigatorias = self.colunas_numericas + self.colunas_categoricas + ["song", "performer", "chart_success_tier"]
        self.df_original = (
            df_bruto.drop_duplicates()
            .dropna(subset=colunas_obrigatorias)
            .reset_index(drop=True)
        )
        self.serie_song_busca = self.df_original["song"].astype(str).str.strip().str.casefold()
        self.serie_performer_busca = self.df_original["performer"].astype(str).str.strip().str.casefold()

        self._construir_interface()
        self.filtrar_tabela()

    def _configurar_estilo(self):
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("Header.TFrame", background="#1e293b")
        style.configure(
            "HeaderTitle.TLabel",
            background="#1e293b",
            foreground="#f8fafc",
            font=("Segoe UI", 15, "bold"),
        )
        style.configure(
            "HeaderSub.TLabel",
            background="#1e293b",
            foreground="#cbd5e1",
            font=("Segoe UI", 10),
        )
        style.configure("CardTitle.TLabel", font=("Segoe UI", 11, "bold"), foreground="#0f172a")
        style.configure("PredBig.TLabel", font=("Segoe UI", 13, "bold"), foreground="#1d4ed8")
        style.configure("RealLabel.TLabel", font=("Segoe UI", 10, "bold"), foreground="#334155")
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _construir_interface(self):
        # Barra de cabeçalho
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(18, 12))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Billboard Hot 100 — Previsão de Sucesso Musical (Random Forest)",
            style="HeaderTitle.TLabel",
        ).pack(anchor="w")

        texto_sub = (
            f"Modelo exportado: {self.caminho_modelo.name}   |   "
            f"Acurácia de validação (30%): {self.acuracia * 100:.2f}%   |   "
            f"Músicas disponíveis para consulta: {len(self.df_original):,}".replace(",", ".")
        )
        ttk.Label(header, text=texto_sub, style="HeaderSub.TLabel").pack(anchor="w", pady=(2, 0))

        # Abas principais
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=10)

        self.aba_existente = ttk.Frame(self.notebook, padding=10)
        self.aba_externa = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(
            self.aba_existente,
            text="  1. Buscar e Prever Música do Dataset  ",
        )
        self.notebook.add(
            self.aba_externa,
            text="  2. Prever Música Externa (Atributos Manuais)  ",
        )

        self._construir_aba_existente()
        self._construir_aba_externa()

    def _construir_aba_existente(self):
        # Painel dividido: Esquerda (Busca e Tabela) | Direita (Campos e Resultado da Previsão)
        paned = ttk.PanedWindow(self.aba_existente, orient="horizontal")
        paned.pack(fill="both", expand=True)

        painel_esq = ttk.Frame(paned, padding=(4, 4))
        painel_dir = ttk.Frame(paned, padding=(8, 4))
        paned.add(painel_esq, weight=3)
        paned.add(painel_dir, weight=2)

        # --- ESQUERDA: Busca + Lista de Músicas do Dataset ---
        quadro_busca = ttk.LabelFrame(
            painel_esq,
            text=" Pesquisar no Dataset Original (clique em uma música para carregar) ",
            padding=10,
        )
        quadro_busca.pack(fill="both", expand=True)

        linha_filtro = ttk.Frame(quadro_busca)
        linha_filtro.pack(fill="x", pady=(0, 8))

        ttk.Label(linha_filtro, text="Filtro (música ou artista):").pack(side="left", padx=(0, 6))
        self.var_filtro = tk.StringVar()
        entrada_filtro = ttk.Entry(linha_filtro, textvariable=self.var_filtro)
        entrada_filtro.pack(side="left", fill="x", expand=True, padx=(0, 6))
        entrada_filtro.bind("<KeyRelease>", lambda _e: self.filtrar_tabela())
        entrada_filtro.bind("<Return>", lambda _e: self.filtrar_tabela())

        ttk.Button(linha_filtro, text="Filtrar", command=self.filtrar_tabela).pack(side="left", padx=(0, 4))
        ttk.Button(
            linha_filtro,
            text="Limpar",
            command=lambda: (self.var_filtro.set(""), self.filtrar_tabela()),
        ).pack(side="left")

        # Botões de acesso rápido para testar músicas conhecidas
        linha_exemplos = ttk.Frame(quadro_busca)
        linha_exemplos.pack(fill="x", pady=(0, 8))
        ttk.Label(linha_exemplos, text="Exemplos rápidos:").pack(side="left", padx=(0, 6))

        exemplos = [
            ("Blinding Lights", "The Weeknd"),
            ("Rolling In The Deep", "Adele"),
            ("Circles", "Post Malone"),
            ("Party Rock Anthem", "LMFAO Featuring Lauren Bennett & GoonRock"),
        ]
        for musica_ex, artista_ex in exemplos:
            ttk.Button(
                linha_exemplos,
                text=musica_ex,
                command=lambda m=musica_ex, a=artista_ex: self.selecionar_exemplo(m, a),
            ).pack(side="left", padx=2)

        # Tabela Treeview
        colunas_tree = ("song", "performer", "era", "pop", "tier")
        frame_tabela = ttk.Frame(quadro_busca)
        frame_tabela.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            frame_tabela,
            columns=colunas_tree,
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("song", text="Música")
        self.tree.heading("performer", text="Artista")
        self.tree.heading("era", text="Época")
        self.tree.heading("pop", text="Pop.")
        self.tree.heading("tier", text="Classificação Real")

        self.tree.column("song", width=185, anchor="w")
        self.tree.column("performer", width=175, anchor="w")
        self.tree.column("era", width=130, anchor="w")
        self.tree.column("pop", width=50, anchor="center")
        self.tree.column("tier", width=130, anchor="w")

        scroll_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.ao_selecionar_na_tabela)
        self.tree.bind("<Double-1>", lambda _e: self.prever_musica_existente())

        self.lbl_contagem = ttk.Label(quadro_busca, text="")
        self.lbl_contagem.pack(anchor="w", pady=(6, 0))

        # --- DIREITA: Entrada Manual + Resultado da Previsão ---
        quadro_form = ttk.LabelFrame(
            painel_dir,
            text=" Dados da Música Selecionada / Busca Direta ",
            padding=10,
        )
        quadro_form.pack(fill="x", pady=(0, 8))

        ttk.Label(quadro_form, text="Nome da Música:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_musica = tk.StringVar(value="Blinding Lights")
        ent_musica = ttk.Entry(quadro_form, textvariable=self.var_musica, width=38)
        ent_musica.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)
        ent_musica.bind("<Return>", lambda _e: self.prever_musica_existente())

        ttk.Label(quadro_form, text="Nome do Artista:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_artista = tk.StringVar(value="The Weeknd")
        ent_artista = ttk.Entry(quadro_form, textvariable=self.var_artista, width=38)
        ent_artista.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=4)
        ent_artista.bind("<Return>", lambda _e: self.prever_musica_existente())

        quadro_form.columnconfigure(1, weight=1)

        btn_prever = ttk.Button(
            quadro_form,
            text="Prever Classificação com Random Forest",
            style="Primary.TButton",
            command=self.prever_musica_existente,
        )
        btn_prever.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2))

        # Quadro de Resultado
        quadro_res = ttk.LabelFrame(
            painel_dir,
            text=" Resultado da Previsão do Modelo ",
            padding=10,
        )
        quadro_res.pack(fill="both", expand=True)

        self.lbl_musica_res = ttk.Label(quadro_res, text="Selecione ou busque uma música", style="CardTitle.TLabel")
        self.lbl_musica_res.pack(anchor="w")

        self.lbl_previsao_res = ttk.Label(quadro_res, text="Previsão: —", style="PredBig.TLabel", wraplength=390)
        self.lbl_previsao_res.pack(anchor="w", pady=(6, 2))

        self.lbl_real_res = ttk.Label(quadro_res, text="Classificação real no dataset: —", style="RealLabel.TLabel")
        self.lbl_real_res.pack(anchor="w", pady=(0, 2))

        self.lbl_status_acerto = ttk.Label(quadro_res, text="", font=("Segoe UI", 9, "bold"))
        self.lbl_status_acerto.pack(anchor="w", pady=(0, 8))

        ttk.Separator(quadro_res, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(quadro_res, text="Probabilidade estimada por categoria:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))

        self.barras_prob = {}
        self.labels_prob = {}
        frame_probs = ttk.Frame(quadro_res)
        frame_probs.pack(fill="x", pady=(0, 8))

        for i, classe in enumerate(self.classes):
            ttk.Label(frame_probs, text=classe, width=22, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            barra = ttk.Progressbar(frame_probs, orient="horizontal", length=140, mode="determinate", maximum=100)
            barra.grid(row=i, column=1, sticky="ew", padx=6, pady=2)
            lbl_p = ttk.Label(frame_probs, text="0.0%", width=8, anchor="e")
            lbl_p.grid(row=i, column=2, sticky="e", pady=2)
            self.barras_prob[classe] = barra
            self.labels_prob[classe] = lbl_p
        frame_probs.columnconfigure(1, weight=1)

        ttk.Separator(quadro_res, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(
            quadro_res,
            text="Características musicais enviadas ao modelo:",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        self.txt_atributos = tk.Text(
            quadro_res,
            height=8,
            font=("Consolas", 9),
            bg="#f8fafc",
            fg="#0f172a",
            relief="flat",
            state="disabled",
        )
        self.txt_atributos.pack(fill="both", expand=True)

        # Realizar previsão inicial do exemplo padrão
        self.root.after(100, self.prever_musica_existente)

    def _construir_aba_externa(self):
        frame_sup = ttk.Frame(self.aba_externa)
        frame_sup.pack(fill="both", expand=True)

        quadro_entradas = ttk.LabelFrame(
            frame_sup,
            text=" Informar Características Musicais da Música Externa (Inédita) ",
            padding=12,
        )
        quadro_entradas.pack(side="left", fill="both", expand=True, padx=(0, 8))

        quadro_saida_ext = ttk.LabelFrame(
            frame_sup,
            text=" Previsão para a Música Externa ",
            padding=12,
        )
        quadro_saida_ext.pack(side="right", fill="both", expand=True)

        # Identificação
        ttk.Label(quadro_entradas, text="Nome da Música:").grid(row=0, column=0, sticky="w", pady=3)
        self.var_ext_musica = tk.StringVar(value="Midnight Horizon (Inédita)")
        ttk.Entry(quadro_entradas, textvariable=self.var_ext_musica, width=28).grid(row=0, column=1, sticky="ew", padx=6, pady=3)

        ttk.Label(quadro_entradas, text="Nome do Artista:").grid(row=0, column=2, sticky="w", padx=(10, 0), pady=3)
        self.var_ext_artista = tk.StringVar(value="Aurora Synth")
        ttk.Entry(quadro_entradas, textvariable=self.var_ext_artista, width=28).grid(row=0, column=3, sticky="ew", padx=6, pady=3)

        # Campos numéricos organizados em 2 colunas
        definicoes_campos = [
            ("spotify_track_duration_ms", "Duração (ms):", "198000"),
            ("spotify_track_popularity", "Popularidade Spotify (0–100):", "88"),
            ("danceability", "Danceability (0–1):", "0.78"),
            ("energy", "Energy (0–1):", "0.82"),
            ("valence", "Valence (0–1):", "0.68"),
            ("tempo", "Tempo (BPM):", "124.0"),
            ("loudness", "Loudness (dB):", "-4.5"),
            ("acousticness", "Acousticness (0–1):", "0.04"),
            ("speechiness", "Speechiness (0–1):", "0.055"),
            ("instrumentalness", "Instrumentalness (0–1):", "0.0"),
            ("liveness", "Liveness (0–1):", "0.11"),
            ("key", "Key (0–11):", "1"),
            ("mode", "Mode (0=Menor, 1=Maior):", "1"),
            ("time_signature", "Time Signature (ex: 4):", "4"),
        ]

        self.vars_numericas_ext = {}
        for idx, (col, rotulo, padrao) in enumerate(definicoes_campos):
            linha = (idx // 2) + 1
            col_base = (idx % 2) * 2
            ttk.Label(quadro_entradas, text=rotulo).grid(
                row=linha, column=col_base, sticky="w", padx=(10 if col_base else 0, 0), pady=4
            )
            var = tk.StringVar(value=padrao)
            ttk.Entry(quadro_entradas, textvariable=var, width=16).grid(
                row=linha, column=col_base + 1, sticky="ew", padx=6, pady=4
            )
            self.vars_numericas_ext[col] = var

        # Categóricas: Explícita e Época
        ttk.Label(quadro_entradas, text="Conteúdo Explícito:").grid(row=8, column=0, sticky="w", pady=6)
        self.var_ext_explicita = tk.StringVar(value="Não (False)")
        cb_exp = ttk.Combobox(
            quadro_entradas,
            textvariable=self.var_ext_explicita,
            values=["Não (False)", "Sim (True)"],
            state="readonly",
            width=20,
        )
        cb_exp.grid(row=8, column=1, sticky="ew", padx=6, pady=6)

        ttk.Label(quadro_entradas, text="Época Musical:").grid(row=8, column=2, sticky="w", padx=(10, 0), pady=6)
        self.var_ext_epoca = tk.StringVar(value="hyper_streaming_short_form_era")
        cb_epoca = ttk.Combobox(
            quadro_entradas,
            textvariable=self.var_ext_epoca,
            values=list(TRADUCAO_EPOCAS.keys()),
            state="readonly",
            width=26,
        )
        cb_epoca.grid(row=8, column=3, sticky="ew", padx=6, pady=6)

        quadro_entradas.columnconfigure(1, weight=1)
        quadro_entradas.columnconfigure(3, weight=1)

        ttk.Button(
            quadro_entradas,
            text="Prever Música Externa com Random Forest",
            style="Primary.TButton",
            command=self.prever_musica_externa,
        ).grid(row=9, column=0, columnspan=4, sticky="ew", pady=(14, 4))

        # Painel de resultado externo
        self.lbl_ext_titulo = ttk.Label(quadro_saida_ext, text="Informe os atributos e clique em Prever", style="CardTitle.TLabel")
        self.lbl_ext_titulo.pack(anchor="w")

        self.lbl_ext_previsao = ttk.Label(quadro_saida_ext, text="Previsão: —", style="PredBig.TLabel", wraplength=360)
        self.lbl_ext_previsao.pack(anchor="w", pady=(10, 12))

        ttk.Label(quadro_saida_ext, text="Probabilidades por categoria:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 6))

        self.barras_prob_ext = {}
        self.labels_prob_ext = {}
        frame_probs_ext = ttk.Frame(quadro_saida_ext)
        frame_probs_ext.pack(fill="x")

        for i, classe in enumerate(self.classes):
            ttk.Label(frame_probs_ext, text=classe, width=22, anchor="w").grid(row=i, column=0, sticky="w", pady=3)
            barra = ttk.Progressbar(frame_probs_ext, orient="horizontal", length=140, mode="determinate", maximum=100)
            barra.grid(row=i, column=1, sticky="ew", padx=6, pady=3)
            lbl_p = ttk.Label(frame_probs_ext, text="0.0%", width=8, anchor="e")
            lbl_p.grid(row=i, column=2, sticky="e", pady=3)
            self.barras_prob_ext[classe] = barra
            self.labels_prob_ext[classe] = lbl_p
        frame_probs_ext.columnconfigure(1, weight=1)

        self.root.after(150, self.prever_musica_externa)

    def filtrar_tabela(self):
        termo = self.var_filtro.get().strip().casefold()
        for item in self.tree.get_children():
            self.tree.delete(item)

        if not termo:
            subconjunto = self.df_original.head(150)
            total_encontrado = len(self.df_original)
        else:
            mascara = self.serie_song_busca.str.contains(termo, na=False, regex=False) | (
                self.serie_performer_busca.str.contains(termo, na=False, regex=False)
            )
            filtrado = self.df_original[mascara]
            total_encontrado = len(filtrado)
            subconjunto = filtrado.head(150)

        for idx, linha in subconjunto.iterrows():
            self.tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    linha["song"],
                    linha["performer"],
                    linha["musical_era"],
                    int(float(linha["spotify_track_popularity"])),
                    linha["chart_success_tier"],
                ),
            )

        self.lbl_contagem.config(
            text=f"Exibindo {len(subconjunto)} de {total_encontrado:,} músicas encontradas (clique em uma linha para prever).".replace(",", ".")
        )

    def selecionar_exemplo(self, musica: str, artista: str):
        self.var_musica.set(musica)
        self.var_artista.set(artista)
        self.prever_musica_existente()

    def ao_selecionar_na_tabela(self, _event=None):
        selecao = self.tree.selection()
        if not selecao:
            return
        idx = int(selecao[0])
        linha = self.df_original.loc[idx]
        self.var_musica.set(str(linha["song"]))
        self.var_artista.set(str(linha["performer"]))
        self._executar_previsao_registro(linha)

    def _preparar_entrada(self, registro_df: pd.DataFrame) -> pd.DataFrame:
        colunas_necessarias = self.colunas_numericas + self.colunas_categoricas
        entrada = registro_df[colunas_necessarias].copy()
        entrada = pd.get_dummies(entrada, columns=self.colunas_categoricas, dtype=int)
        entrada = entrada.reindex(columns=self.colunas_features, fill_value=0)
        return entrada

    def prever_musica_existente(self):
        nome_musica = self.var_musica.get().strip()
        nome_artista = self.var_artista.get().strip()

        if not nome_musica:
            messagebox.showwarning("Atenção", "Digite o nome da música para pesquisar no dataset.")
            return

        chave_m = nome_musica.casefold()
        chave_a = nome_artista.casefold()

        if chave_a:
            resultado = self.df_original[
                (self.serie_song_busca == chave_m) & (self.serie_performer_busca == chave_a)
            ]
            if resultado.empty:
                resultado = self.df_original[
                    self.serie_song_busca.str.contains(chave_m, na=False, regex=False)
                    & self.serie_performer_busca.str.contains(chave_a, na=False, regex=False)
                ]
        else:
            resultado = self.df_original[self.serie_song_busca == chave_m]
            if resultado.empty:
                resultado = self.df_original[
                    self.serie_song_busca.str.contains(chave_m, na=False, regex=False)
                ]

        if resultado.empty:
            messagebox.showinfo(
                "Música não encontrada",
                f"Não foi encontrada a música '{nome_musica}' (artista: '{nome_artista}') no dataset.\n\n"
                "Dica: use a barra de filtro à esquerda para pesquisar pelo nome parcial ou teste na Aba 2 como música externa.",
            )
            return

        linha = resultado.iloc[0]
        self.var_musica.set(str(linha["song"]))
        self.var_artista.set(str(linha["performer"]))
        self._executar_previsao_registro(linha)

    def _executar_previsao_registro(self, linha: pd.Series):
        registro_df = pd.DataFrame([linha])
        entrada = self._preparar_entrada(registro_df)

        previsao = self.modelo.predict(entrada)[0]
        probabilidades = self.modelo.predict_proba(entrada)[0]
        real = str(linha["chart_success_tier"])

        self.lbl_musica_res.config(text=f"{linha['song']} — {linha['performer']}")
        self.lbl_previsao_res.config(
            text=f"Previsão: {TRADUCAO_CATEGORIAS.get(previsao, previsao)}"
        )
        self.lbl_real_res.config(
            text=f"Classificação Real: {TRADUCAO_CATEGORIAS.get(real, real)}"
        )

        if previsao == real:
            self.lbl_status_acerto.config(
                text="✔ O modelo acertou a categoria histórica desta música!",
                foreground="#15803d",
            )
        else:
            self.lbl_status_acerto.config(
                text="ℹ Previsão baseada no perfil acústico diverge da categoria histórica.",
                foreground="#b45309",
            )

        for classe, prob in zip(self.classes, probabilidades):
            pct = prob * 100.0
            self.barras_prob[classe]["value"] = pct
            self.labels_prob[classe].config(text=f"{pct:.1f}%")

        resumo_texto = (
            f"Duração       : {float(linha['spotify_track_duration_ms'])/1000:.1f} s ({int(float(linha['spotify_track_duration_ms']))} ms)\n"
            f"Popularidade  : {int(float(linha['spotify_track_popularity']))} / 100\n"
            f"Danceability  : {float(linha['danceability']):.3f}   |   Energy       : {float(linha['energy']):.3f}\n"
            f"Valence       : {float(linha['valence']):.3f}   |   Tempo (BPM)  : {float(linha['tempo']):.1f}\n"
            f"Loudness (dB) : {float(linha['loudness']):.2f}   |   Acousticness : {float(linha['acousticness']):.4f}\n"
            f"Speechiness   : {float(linha['speechiness']):.4f}   |   Liveness     : {float(linha['liveness']):.4f}\n"
            f"Explícita     : {linha['spotify_track_explicit']}   |   Época        : {linha['musical_era']}"
        )
        self.txt_atributos.config(state="normal")
        self.txt_atributos.delete("1.0", "end")
        self.txt_atributos.insert("1.0", resumo_texto)
        self.txt_atributos.config(state="disabled")

    def prever_musica_externa(self):
        try:
            dados = {}
            for col, var in self.vars_numericas_ext.items():
                dados[col] = float(var.get().strip().replace(",", "."))
        except ValueError:
            messagebox.showerror(
                "Valor inválido",
                "Todos os atributos musicais numéricos devem conter números válidos.",
            )
            return

        dados["spotify_track_explicit"] = "Sim" in self.var_ext_explicita.get()
        dados["musical_era"] = self.var_ext_epoca.get().strip()

        registro_df = pd.DataFrame([dados])
        entrada = self._preparar_entrada(registro_df)

        previsao = self.modelo.predict(entrada)[0]
        probabilidades = self.modelo.predict_proba(entrada)[0]

        nome_m = self.var_ext_musica.get().strip() or "Música Externa"
        nome_a = self.var_ext_artista.get().strip() or "Artista"

        self.lbl_ext_titulo.config(text=f"{nome_m} — {nome_a}")
        self.lbl_ext_previsao.config(
            text=f"Previsão: {TRADUCAO_CATEGORIAS.get(previsao, previsao)}"
        )

        for classe, prob in zip(self.classes, probabilidades):
            pct = prob * 100.0
            self.barras_prob_ext[classe]["value"] = pct
            self.labels_prob_ext[classe].config(text=f"{pct:.1f}%")


if __name__ == "__main__":
    janela = tk.Tk()
    app = SistemaBillboardApp(janela)
    janela.mainloop()

