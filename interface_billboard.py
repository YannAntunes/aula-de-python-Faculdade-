from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score


TRADUCAO_CATEGORIAS = {
    "historic_number_one": "Nº 1 Histórico (#1)",
    "top_ten_smash": "Top 10 (#2 a #10)",
    "top_forty_hit": "Top 40 (#11 a #40)",
    "hot_100_entry": "Entrada na Hot 100 (#41 a #100)",
}

TRADUCAO_EPOCAS = {
    "golden_rock_soul_era": "Era de Ouro Rock & Soul (1958–1979)",
    "mtv_synth_pop_boom": "Era MTV & Synth-Pop (1980–1999)",
    "digital_streaming_explosion": "Era Digital & Streaming (2000–2014)",
    "hyper_streaming_short_form_era": "Hiper-Streaming Atual (2015+)",
}

EPOCA_PARA_CHAVE = {v: k for k, v in TRADUCAO_EPOCAS.items()}

PERFIS_EXTERNOS = {
    "Pop Dançante (Hit Atual)": {
        "musica": "Midnight Horizon (Inédita)",
        "artista": "Aurora Synth",
        "duracao_s": "198",
        "popularidade": "88",
        "danceability": "0.78",
        "energy": "0.82",
        "valence": "0.68",
        "tempo": "124",
        "loudness": "-4.5",
        "acousticness": "0.04",
        "speechiness": "0.055",
        "instrumentalness": "0.0",
        "liveness": "0.11",
        "key": "1",
        "mode": "Maior (1)",
        "time_signature": "4",
        "explicita": "Não",
        "epoca": "Hiper-Streaming Atual (2015+)",
    },
    "Balada Acústica": {
        "musica": "Chuva na Janela",
        "artista": "Duo Acústico",
        "duracao_s": "235",
        "popularidade": "62",
        "danceability": "0.42",
        "energy": "0.31",
        "valence": "0.25",
        "tempo": "78",
        "loudness": "-9.2",
        "acousticness": "0.84",
        "speechiness": "0.032",
        "instrumentalness": "0.002",
        "liveness": "0.10",
        "key": "4",
        "mode": "Menor (0)",
        "time_signature": "4",
        "explicita": "Não",
        "epoca": "Era Digital & Streaming (2000–2014)",
    },
    "Rap / Trap Energético": {
        "musica": "Noite na Cidade",
        "artista": "MC Horizonte",
        "duracao_s": "175",
        "popularidade": "81",
        "danceability": "0.86",
        "energy": "0.74",
        "valence": "0.49",
        "tempo": "140",
        "loudness": "-5.1",
        "acousticness": "0.08",
        "speechiness": "0.28",
        "instrumentalness": "0.0",
        "liveness": "0.14",
        "key": "7",
        "mode": "Menor (0)",
        "time_signature": "4",
        "explicita": "Sim",
        "epoca": "Hiper-Streaming Atual (2015+)",
    },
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
        self.root.title("Billboard Hot 100 — Previsão de Sucesso Musical")
        self.root.geometry("1140x740")
        self.root.minsize(980, 660)

        self._configurar_estilo()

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
            font=("Segoe UI", 16, "bold"),
        )
        style.configure(
            "HeaderSub.TLabel",
            background="#1e293b",
            foreground="#cbd5e1",
            font=("Segoe UI", 10),
        )
        style.configure("CardTitle.TLabel", font=("Segoe UI", 12, "bold"), foreground="#0f172a")
        style.configure("PredBig.TLabel", font=("Segoe UI", 14, "bold"), foreground="#1d4ed8")
        style.configure("RealLabel.TLabel", font=("Segoe UI", 10, "bold"), foreground="#334155")
        style.configure("InfoMuted.TLabel", font=("Segoe UI", 9), foreground="#475569")
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8))
        style.configure("Treeview", rowheight=27, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _construir_interface(self):
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(20, 14))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Previsão de Sucesso Musical — Billboard Hot 100",
            style="HeaderTitle.TLabel",
        ).pack(anchor="w")

        texto_sub = (
            f"Modelo: Floresta Aleatória (Random Forest)   |   "
            f"Acurácia na validação: {self.acuracia * 100:.2f}%   |   "
            f"Catálogo disponível: {len(self.df_original):,} músicas".replace(",", ".")
        )
        ttk.Label(header, text=texto_sub, style="HeaderSub.TLabel").pack(anchor="w", pady=(3, 0))

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=10)

        self.aba_existente = ttk.Frame(self.notebook, padding=10)
        self.aba_externa = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.aba_existente, text="  1. Músicas do Catálogo (Billboard)  ")
        self.notebook.add(self.aba_externa, text="  2. Testar Música Externa (Fora do Catálogo)  ")

        self._construir_aba_existente()
        self._construir_aba_externa()

    def _construir_aba_existente(self):
        paned = ttk.PanedWindow(self.aba_existente, orient="horizontal")
        paned.pack(fill="both", expand=True)

        painel_esq = ttk.Frame(paned, padding=(4, 4))
        painel_dir = ttk.Frame(paned, padding=(10, 4))
        paned.add(painel_esq, weight=3)
        paned.add(painel_dir, weight=2)

        # --- ESQUERDA: Busca e Tabela ---
        quadro_busca = ttk.LabelFrame(
            painel_esq,
            text=" Pesquisar Música no Catálogo (clique em uma linha para prever) ",
            padding=10,
        )
        quadro_busca.pack(fill="both", expand=True)

        linha_filtro = ttk.Frame(quadro_busca)
        linha_filtro.pack(fill="x", pady=(0, 8))

        ttk.Label(linha_filtro, text="Buscar (música ou artista):").pack(side="left", padx=(0, 6))
        self.var_filtro = tk.StringVar()
        entrada_filtro = ttk.Entry(linha_filtro, textvariable=self.var_filtro)
        entrada_filtro.pack(side="left", fill="x", expand=True, padx=(0, 6))
        entrada_filtro.bind("<KeyRelease>", lambda _e: self.filtrar_tabela())
        entrada_filtro.bind("<Return>", lambda _e: self.filtrar_tabela())

        ttk.Button(linha_filtro, text="Buscar", command=self.filtrar_tabela).pack(side="left", padx=(0, 4))
        ttk.Button(
            linha_filtro,
            text="Limpar",
            command=lambda: (self.var_filtro.set(""), self.filtrar_tabela()),
        ).pack(side="left")

        linha_exemplos = ttk.Frame(quadro_busca)
        linha_exemplos.pack(fill="x", pady=(0, 8))
        ttk.Label(linha_exemplos, text="Exemplos rápidos:").pack(side="left", padx=(0, 6))

        exemplos = [
            ("Blinding Lights", "The Weeknd"),
            ("Rolling In The Deep", "Adele"),
            ("Circles", "Post Malone"),
            ("Work", "Rihanna Featuring Drake"),
        ]
        for musica_ex, artista_ex in exemplos:
            ttk.Button(
                linha_exemplos,
                text=musica_ex,
                command=lambda m=musica_ex, a=artista_ex: self.selecionar_exemplo(m, a),
            ).pack(side="left", padx=2)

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
        self.tree.heading("era", text="Época Musical")
        self.tree.heading("pop", text="Pop.")
        self.tree.heading("tier", text="Classificação Real")

        self.tree.column("song", width=175, anchor="w")
        self.tree.column("performer", width=165, anchor="w")
        self.tree.column("era", width=180, anchor="w")
        self.tree.column("pop", width=48, anchor="center")
        self.tree.column("tier", width=155, anchor="w")

        scroll_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.ao_selecionar_na_tabela)
        self.tree.bind("<Double-1>", lambda _e: self.prever_musica_existente())

        self.lbl_contagem = ttk.Label(quadro_busca, text="")
        self.lbl_contagem.pack(anchor="w", pady=(6, 0))

        # --- DIREITA: Formulário + Resultado ---
        quadro_form = ttk.LabelFrame(
            painel_dir,
            text=" Música Selecionada ",
            padding=10,
        )
        quadro_form.pack(fill="x", pady=(0, 8))

        ttk.Label(quadro_form, text="Nome da Música:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_musica = tk.StringVar(value="Blinding Lights")
        ent_musica = ttk.Entry(quadro_form, textvariable=self.var_musica, width=36)
        ent_musica.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)
        ent_musica.bind("<Return>", lambda _e: self.prever_musica_existente())

        ttk.Label(quadro_form, text="Nome do Artista:").grid(row=1, column=0, sticky="w", pady=4)
        self.var_artista = tk.StringVar(value="The Weeknd")
        ent_artista = ttk.Entry(quadro_form, textvariable=self.var_artista, width=36)
        ent_artista.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=4)
        ent_artista.bind("<Return>", lambda _e: self.prever_musica_existente())

        quadro_form.columnconfigure(1, weight=1)

        ttk.Button(
            quadro_form,
            text="Prever Classificação da Música",
            style="Primary.TButton",
            command=self.prever_musica_existente,
        ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 2))

        quadro_res = ttk.LabelFrame(
            painel_dir,
            text=" Resultado da Previsão ",
            padding=12,
        )
        quadro_res.pack(fill="both", expand=True)

        self.lbl_musica_res = ttk.Label(quadro_res, text="Selecione uma música", style="CardTitle.TLabel", wraplength=400)
        self.lbl_musica_res.pack(anchor="w")

        self.lbl_previsao_res = ttk.Label(quadro_res, text="Previsão: —", style="PredBig.TLabel", wraplength=400)
        self.lbl_previsao_res.pack(anchor="w", pady=(8, 2))

        self.lbl_real_res = ttk.Label(quadro_res, text="Classificação Real: —", style="RealLabel.TLabel")
        self.lbl_real_res.pack(anchor="w", pady=(0, 2))

        self.lbl_status_acerto = ttk.Label(quadro_res, text="", font=("Segoe UI", 9, "bold"))
        self.lbl_status_acerto.pack(anchor="w", pady=(0, 8))

        ttk.Separator(quadro_res, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(quadro_res, text="Chance estimada em cada faixa:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))

        self.barras_prob = {}
        self.labels_prob = {}
        frame_probs = ttk.Frame(quadro_res)
        frame_probs.pack(fill="x", pady=(0, 8))

        ordem_classes = ["historic_number_one", "top_ten_smash", "top_forty_hit", "hot_100_entry"]
        for i, classe in enumerate(ordem_classes):
            ttk.Label(frame_probs, text=TRADUCAO_CATEGORIAS[classe], width=28, anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            barra = ttk.Progressbar(frame_probs, orient="horizontal", length=120, mode="determinate", maximum=100)
            barra.grid(row=i, column=1, sticky="ew", padx=6, pady=2)
            lbl_p = ttk.Label(frame_probs, text="0.0%", width=7, anchor="e")
            lbl_p.grid(row=i, column=2, sticky="e", pady=2)
            self.barras_prob[classe] = barra
            self.labels_prob[classe] = lbl_p
        frame_probs.columnconfigure(1, weight=1)

        ttk.Separator(quadro_res, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(
            quadro_res,
            text="Perfil sonoro da música (dados enviados ao modelo):",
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

        self.root.after(100, self.prever_musica_existente)

    def _construir_aba_externa(self):
        # Faixa explicativa simples no topo
        aviso = ttk.Frame(self.aba_externa, padding=(4, 2, 4, 8))
        aviso.pack(fill="x")
        ttk.Label(
            aviso,
            text=(
                "Para músicas que não estão na base da Billboard, o modelo precisa das características musicais "
                "(como energia, dançabilidade e ritmo). Use um perfil pronto abaixo ou preencha os valores manualmente:"
            ),
            style="InfoMuted.TLabel",
            wraplength=1060,
        ).pack(anchor="w")

        # Barra de perfis prontos para apresentação
        barra_perfis = ttk.Frame(aviso)
        barra_perfis.pack(fill="x", pady=(6, 0))
        ttk.Label(barra_perfis, text="Preencher exemplo pronto:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        for nome_perfil in PERFIS_EXTERNOS:
            ttk.Button(
                barra_perfis,
                text=nome_perfil,
                command=lambda np=nome_perfil: self.aplicar_perfil_externo(np),
            ).pack(side="left", padx=3)

        frame_sup = ttk.Frame(self.aba_externa)
        frame_sup.pack(fill="both", expand=True)

        quadro_entradas = ttk.LabelFrame(
            frame_sup,
            text=" Características da Música Externa ",
            padding=12,
        )
        quadro_entradas.pack(side="left", fill="both", expand=True, padx=(0, 10))

        quadro_saida_ext = ttk.LabelFrame(
            frame_sup,
            text=" Resultado da Previsão ",
            padding=14,
        )
        quadro_saida_ext.pack(side="right", fill="both", expand=True)

        # Identificação
        ttk.Label(quadro_entradas, text="Nome da Música:").grid(row=0, column=0, sticky="w", pady=4)
        self.var_ext_musica = tk.StringVar()
        ttk.Entry(quadro_entradas, textvariable=self.var_ext_musica, width=26).grid(row=0, column=1, sticky="ew", padx=6, pady=4)

        ttk.Label(quadro_entradas, text="Nome do Artista:").grid(row=0, column=2, sticky="w", padx=(10, 0), pady=4)
        self.var_ext_artista = tk.StringVar()
        ttk.Entry(quadro_entradas, textvariable=self.var_ext_artista, width=26).grid(row=0, column=3, sticky="ew", padx=6, pady=4)

        definicoes_campos = [
            ("duracao_s", "Duração (segundos):", "198"),
            ("popularidade", "Popularidade (0 a 100):", "88"),
            ("danceability", "Dançabilidade (0 a 1):", "0.78"),
            ("energy", "Energia (0 a 1):", "0.82"),
            ("valence", "Positividade / Astral (0 a 1):", "0.68"),
            ("tempo", "Ritmo / Velocidade (BPM):", "124"),
            ("loudness", "Volume Médio (dB):", "-4.5"),
            ("acousticness", "Acústica (0 a 1):", "0.04"),
            ("speechiness", "Presença de Fala/Rap (0 a 1):", "0.055"),
            ("instrumentalness", "Instrumental (0 a 1):", "0.0"),
            ("liveness", "Som Ao Vivo (0 a 1):", "0.11"),
            ("key", "Tom Musical (0 a 11):", "1"),
            ("time_signature", "Compasso (ex: 4):", "4"),
        ]

        self.vars_externa = {}
        for idx, (chave, rotulo, padrao) in enumerate(definicoes_campos):
            linha = (idx // 2) + 1
            col_base = (idx % 2) * 2
            ttk.Label(quadro_entradas, text=rotulo).grid(
                row=linha, column=col_base, sticky="w", padx=(10 if col_base else 0, 0), pady=4
            )
            var = tk.StringVar(value=padrao)
            ttk.Entry(quadro_entradas, textvariable=var, width=16).grid(
                row=linha, column=col_base + 1, sticky="ew", padx=6, pady=4
            )
            self.vars_externa[chave] = var

        # Modo (Maior/Menor) na posição restante da grade
        ttk.Label(quadro_entradas, text="Escala / Modo:").grid(row=7, column=2, sticky="w", padx=(10, 0), pady=4)
        self.var_ext_mode = tk.StringVar(value="Maior (1)")
        ttk.Combobox(
            quadro_entradas,
            textvariable=self.var_ext_mode,
            values=["Maior (1)", "Menor (0)"],
            state="readonly",
            width=16,
        ).grid(row=7, column=3, sticky="ew", padx=6, pady=4)

        # Conteúdo Explícito e Época
        ttk.Label(quadro_entradas, text="Letra Explícita:").grid(row=8, column=0, sticky="w", pady=6)
        self.var_ext_explicita = tk.StringVar(value="Não")
        ttk.Combobox(
            quadro_entradas,
            textvariable=self.var_ext_explicita,
            values=["Não", "Sim"],
            state="readonly",
            width=18,
        ).grid(row=8, column=1, sticky="ew", padx=6, pady=6)

        ttk.Label(quadro_entradas, text="Época Musical:").grid(row=8, column=2, sticky="w", padx=(10, 0), pady=6)
        self.var_ext_epoca = tk.StringVar(value="Hiper-Streaming Atual (2015+)")
        ttk.Combobox(
            quadro_entradas,
            textvariable=self.var_ext_epoca,
            values=list(TRADUCAO_EPOCAS.values()),
            state="readonly",
            width=28,
        ).grid(row=8, column=3, sticky="ew", padx=6, pady=6)

        quadro_entradas.columnconfigure(1, weight=1)
        quadro_entradas.columnconfigure(3, weight=1)

        ttk.Button(
            quadro_entradas,
            text="Prever Desempenho da Música Externa",
            style="Primary.TButton",
            command=self.prever_musica_externa,
        ).grid(row=9, column=0, columnspan=4, sticky="ew", pady=(14, 4))

        # Painel de Resultado Externo
        self.lbl_ext_titulo = ttk.Label(quadro_saida_ext, text="Aguardando previsão...", style="CardTitle.TLabel", wraplength=360)
        self.lbl_ext_titulo.pack(anchor="w")

        self.lbl_ext_previsao = ttk.Label(quadro_saida_ext, text="Previsão: —", style="PredBig.TLabel", wraplength=360)
        self.lbl_ext_previsao.pack(anchor="w", pady=(10, 14))

        ttk.Separator(quadro_saida_ext, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(quadro_saida_ext, text="Chance estimada em cada faixa:", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(4, 6))

        self.barras_prob_ext = {}
        self.labels_prob_ext = {}
        frame_probs_ext = ttk.Frame(quadro_saida_ext)
        frame_probs_ext.pack(fill="x")

        ordem_classes = ["historic_number_one", "top_ten_smash", "top_forty_hit", "hot_100_entry"]
        for i, classe in enumerate(ordem_classes):
            ttk.Label(frame_probs_ext, text=TRADUCAO_CATEGORIAS[classe], width=28, anchor="w").grid(row=i, column=0, sticky="w", pady=4)
            barra = ttk.Progressbar(frame_probs_ext, orient="horizontal", length=120, mode="determinate", maximum=100)
            barra.grid(row=i, column=1, sticky="ew", padx=6, pady=4)
            lbl_p = ttk.Label(frame_probs_ext, text="0.0%", width=7, anchor="e")
            lbl_p.grid(row=i, column=2, sticky="e", pady=4)
            self.barras_prob_ext[classe] = barra
            self.labels_prob_ext[classe] = lbl_p
        frame_probs_ext.columnconfigure(1, weight=1)

        # Carregar primeiro perfil pronto na inicialização
        self.root.after(150, lambda: self.aplicar_perfil_externo("Pop Dançante (Hit Atual)"))

    def aplicar_perfil_externo(self, nome_perfil: str):
        perfil = PERFIS_EXTERNOS[nome_perfil]
        self.var_ext_musica.set(perfil["musica"])
        self.var_ext_artista.set(perfil["artista"])
        for chave, var in self.vars_externa.items():
            var.set(perfil[chave])
        self.var_ext_mode.set(perfil["mode"])
        self.var_ext_explicita.set(perfil["explicita"])
        self.var_ext_epoca.set(perfil["epoca"])
        self.prever_musica_externa()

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
            epoca_pt = TRADUCAO_EPOCAS.get(str(linha["musical_era"]), str(linha["musical_era"]))
            tier_pt = TRADUCAO_CATEGORIAS.get(str(linha["chart_success_tier"]), str(linha["chart_success_tier"]))
            self.tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    linha["song"],
                    linha["performer"],
                    epoca_pt,
                    int(float(linha["spotify_track_popularity"])),
                    tier_pt,
                ),
            )

        self.lbl_contagem.config(
            text=f"Mostrando {len(subconjunto)} de {total_encontrado:,} músicas encontradas (clique em uma linha para testar).".replace(",", ".")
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
            messagebox.showwarning("Atenção", "Digite o nome da música para pesquisar no catálogo.")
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
                f"Não foi encontrada a música '{nome_musica}' (artista: '{nome_artista}') no catálogo.\n\n"
                "Use a barra de busca à esquerda ou teste na aba 'Testar Música Externa'.",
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
                text="ℹ A previsão difere da categoria histórica real.",
                foreground="#b45309",
            )

        for classe, prob in zip(self.classes, probabilidades):
            pct = prob * 100.0
            self.barras_prob[classe]["value"] = pct
            self.labels_prob[classe].config(text=f"{pct:.1f}%")

        explicita_pt = "Sim" if str(linha["spotify_track_explicit"]).strip().lower() == "true" else "Não"
        epoca_pt = TRADUCAO_EPOCAS.get(str(linha["musical_era"]), str(linha["musical_era"]))

        resumo_texto = (
            f"Duração       : {float(linha['spotify_track_duration_ms'])/1000:.1f} s\n"
            f"Popularidade  : {int(float(linha['spotify_track_popularity']))} / 100\n"
            f"Dançabilidade : {float(linha['danceability']):.2f}   |   Energia      : {float(linha['energy']):.2f}\n"
            f"Positividade  : {float(linha['valence']):.2f}   |   Ritmo (BPM)  : {float(linha['tempo']):.1f}\n"
            f"Volume (dB)   : {float(linha['loudness']):.2f}   |   Acústica     : {float(linha['acousticness']):.3f}\n"
            f"Fala / Rap    : {float(linha['speechiness']):.3f}   |   Ao Vivo      : {float(linha['liveness']):.3f}\n"
            f"Explícita     : {explicita_pt}    |   Época        : {epoca_pt}"
        )
        self.txt_atributos.config(state="normal")
        self.txt_atributos.delete("1.0", "end")
        self.txt_atributos.insert("1.0", resumo_texto)
        self.txt_atributos.config(state="disabled")

    def prever_musica_externa(self):
        try:
            valores = {
                chave: float(var.get().strip().replace(",", "."))
                for chave, var in self.vars_externa.items()
            }
        except ValueError:
            messagebox.showerror(
                "Valor inválido",
                "Todos os campos numéricos devem conter apenas números válidos (use ponto ou vírgula).",
            )
            return

        dados = {
            "spotify_track_duration_ms": valores["duracao_s"] * 1000.0,
            "spotify_track_popularity": valores["popularidade"],
            "danceability": valores["danceability"],
            "energy": valores["energy"],
            "valence": valores["valence"],
            "tempo": valores["tempo"],
            "loudness": valores["loudness"],
            "acousticness": valores["acousticness"],
            "speechiness": valores["speechiness"],
            "instrumentalness": valores["instrumentalness"],
            "liveness": valores["liveness"],
            "key": valores["key"],
            "mode": 1.0 if "1" in self.var_ext_mode.get() else 0.0,
            "time_signature": valores["time_signature"],
            "spotify_track_explicit": self.var_ext_explicita.get() == "Sim",
            "musical_era": EPOCA_PARA_CHAVE.get(
                self.var_ext_epoca.get(), "hyper_streaming_short_form_era"
            ),
        }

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
