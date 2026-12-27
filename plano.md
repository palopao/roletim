# Plano da App (Streamlit + Componente HTML/JS, sem armazenamento)

**Nome:** Roletim

## Estilo e base
- Stack: **Streamlit** em Python (estado apenas em `st.session_state`, zero base de dados) + componente `st.components.v2.component` com HTML/CSS/JS separados para a roleta animada em `<canvas>`.
- Paleta: tema escuro em tons de azul profundo (estética de cinema/música).

## Layout
- Título "Roletim" no topo com ícone.
- Caixa de texto para adicionar itens (máx. 30 caracteres) com `on_change` para adicionar ao carregar Enter.
- Separador visual "ou" entre a caixa de texto e o popover de imagem.
- À direita, popover "Inserir imagem" com `st.file_uploader` (png, jpg, jpeg, webp) que aceita **múltiplos ficheiros** (`accept_multiple_files=True`).
- Quando existem itens, lista em caixas com borda (`st.container(border=True)`), cada linha com número, botões `↑` / `↓` (mover) e `×` (apagar). Linhas movidas recebem animação CSS curta.
- Botão **Apagar todas** limpa também o controlo de imagem já processada, permitindo re-processar a mesma imagem depois de apagar a lista.
- Botões **Gerar roleta** e **Gerar imagem** visíveis enquanto houver itens.
- Escolher roleta define `st.session_state["mode"] = "wheel"`; escolher imagem define `mode = "poster"`.

## Botão "Inserir imagem"
- Mostra indicador de progresso (`st.status` + `st.progress`) enquanto descodifica.
- Aceita **várias imagens de uma vez**; os itens de todas são juntados numa única lista.
- Se a imagem for um PNG Roletim (metadados iTXt `roletim_data`): recupera a lista guardada (fonte de verdade).
- Se for outra imagem: tenta OCR com Tesseract (`lang="por+eng"`, `--psm 6`); se encontrar texto útil, preenche a lista e mostra aviso de que pode conter erros. O aviso fica até o utilizador confirmar ou fechar.
- Erros claros (imagem inválida, Tesseract não instalado, faltam idiomas, sem texto útil) com opção de tentar novamente.
- Se apagar a lista manualmente e selecionar a mesma imagem outra vez, ela é processada novamente (o controlo de hash é resetado ao apagar).

## Caixa de texto e caixinhas
- Máximo de 30 caracteres por item.
- Enter cria a caixinha e limpa a caixa.
- Ao descodificar imagem, as caixinhas são atualizadas com os itens lidos.
- Botões de roleta e imagem mantêm-se visíveis enquanto houver itens.

## Roleta (HTML/JS)
- Componente personalizado (`st.components.v2.component`) que desenha a roleta num `<canvas>` com as cores da lista.
- Ao clicar, gira durante uns segundos e seleciona um item aleatoriamente.
- Após o sorteio, mostra o resultado com `st.success` e botão **Remover o vencedor** (remove da lista em memória e atualiza a roleta).
- Não usa `streamlit_extras`.

## Edição de imagem (póster)
- Abre logo com um expander "Personalizar cartaz" (expanded=True) e pré-visualização imediata.
- Opções de **fundo** (presets: Azul meia-noite, Luz de cinema, Azul petróleo, Indigo, Violeta, Ameixa, Vinho, Floresta, Esmeralda, Terracota, Chocolate, Carvão, Noite rosa, ou Personalizada via color picker).
- **Tipo de letra**: Sem serifa, Lato, Cabin, Arimo, Carlito, Serifada, Caladea, Monoespaçada (com fallback para fonte padrão se não encontrar o ficheiro).
- **Tamanho**: slider do texto (20–60), título (24–120), largura da imagem (600–1600 px, passo 20).
- **Cores**: texto e destaque (color pickers).
- **Estilos**: Póster, Recibo, Cassete, Festival, Capa de álbum, Minimalista (cada um com dimensões, margens e decorações próprias).
- **Outros controlos**: alinhamento (Esquerda/Centro/Direita), espaçamento (Compacto/Confortável/Espaçado), nº de colunas (1/2/3), texto a negrito, numeração, assinatura.
- Botão **Transferir imagem** para descarregar o PNG.
- **Informação escondida**: os dados da lista são embutidos nos metadados do PNG (chunk `iTXt` com chave `roletim_data`, JSON `{"version": 1, "items": [...]}`). Aviso de que compressões fortes em redes sociais podem remover estes dados.
