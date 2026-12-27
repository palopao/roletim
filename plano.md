# Plano da App (Streamlit + Componente HTML/JS, sem armazenamento)

**Nome:** Roletim

## Estilo e base
- Stack: **Streamlit** em Python (estado apenas em `st.session_state`, zero base de dados) + componente **HTML/JS** (`st.components.v1.html`) para a roleta animada.
- Paleta: tema escuro em tons de azul profundo (estética de cinema/música).

## Layout
- Nome do site no topo
- Em baixo, caixa de texto para adicionar itens (máx. 30 caracteres), com botão **Inserir imagem** à direita.
- Abaixo da caixa de texto, lista de **caixinhas (chips)** com os itens atuais: cada uma tem botão `×` para apagar e botões `↑` / `↓` para reordenar.
- Assim que existir pelo menos 1 item, mantêm-se sempre visíveis os botões **Gerar roleta** e **Gerar imagem** (usar streamlit_extras.card_selector, por exemplo).
- **Se for escolhida a roleta**: aparece uma roleta grande em baixo (HTML/JS).
- **Se for escolhida a opção de gerar imagem**: aparece pré-visualização imediata (versão predefinida), controlos de edição e botão **Transferir imagem** por baixo.

## Botão "Inserir imagem"
- Mostra indicador de progresso enquanto descodifica.
- Se não encontrar texto/dados úteis: mensagem de erro clara a explicar o que aconteceu e a pedir para tentar novamente.
- Se for uma imagem com o código/dados do próprio site: preenche logo as caixinhas (fonte de verdade).
- Se for outra imagem: tenta extrair texto (OCR); se parecer uma lista de nomes/títulos separados, preenche as caixinhas e mostra um aviso no topo a indicar que pode conter erros e convém confirmar. O aviso fica visível até ser fechado ou até o utilizador editar/confirmar a lista (evitando desaparecer a meio da leitura).

## Caixa de texto e caixinhas
- Máximo de 30 caracteres por item.
- Ao carregar **Enter**, cria uma caixinha em baixo (com `×` e `↑`/`↓`) e limpa a caixa de texto.
- Ao descodificar uma imagem, as caixinhas são atualizadas com os itens lidos.
- Os botões **Gerar imagem** e **Gerar roleta** não desaparecem enquanto houver itens.

## Roleta (HTML/JS)
- Ao clicar, gira durante alguns segundos e seleciona um item aleatoriamente (usa streamlit_extras.let_it_rain para ficar divertido)
- Após o sorteio, mostra o resultado em grande com os botões **Rodar outra vez** e **Remover item** (que remove o vencedor da lista em memória e atualiza a roleta).

## Edição de imagem
- Abre logo com uma versão predefinida.
- Opções de **fundo** (presets em tons de azul/cinema), **tipo de letra**, **tamanho**, **cores** e estilos (ex.: póster, recibo, cassete).
- **Informação escondida**: embutir os dados da lista de forma discreta (ex.: camada/canal ou metadados quando aplicável, com aviso curto de que compressões fortes em redes sociais podem afetar a leitura).