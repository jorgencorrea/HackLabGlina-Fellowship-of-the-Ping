# Guia da equipe: rodar na sua máquina e contribuir

Para os integrantes da Fellowship of the Ping. O [README](README.md) é para o avaliador; este arquivo é para nós.

## 1. Instalar o que precisa (uma vez só)

Você precisa de **Git** e do **uv**. O uv baixa sozinho o Python 3.12 se você não tiver; não é preciso instalar Python à parte.

**Windows (PowerShell):**

```powershell
winget install --id Git.Git -e
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux:**

```bash
# Git: no macOS, `xcode-select --install`; no Ubuntu/Debian, `sudo apt install git`
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Feche e abra o terminal** e confira:

```bash
git --version
uv --version
```

Se é seu primeiro uso do Git, informe seu nome e e-mail (aparecem nos commits):

```bash
git config --global user.name "Seu Nome"
git config --global user.email "seu-email@exemplo.com"
```

## 2. Acesso ao repositório

O repositório é público, então qualquer pessoa consegue baixar. Para **enviar** alterações, o dono (jorgencorrea) precisa te adicionar como colaborador em *Settings → Collaborators*. Mande seu usuário do GitHub no grupo e aceite o convite que chega por e-mail.

Para o `git push` pedir login pelo navegador em vez de senha, o jeito mais simples é instalar o [GitHub CLI](https://cli.github.com/) e rodar `gh auth login` uma vez.

## 3. Baixar e rodar

```bash
git clone https://github.com/jorgencorrea/HackLabGlina-Fellowship-of-the-Ping.git
cd HackLabGlina-Fellowship-of-the-Ping
uv sync                                     # cria o .venv e instala Django, Gunicorn e WhiteNoise
uv run python manage.py migrate             # cria o banco local db.sqlite3
uv run python manage.py runserver 8765
```

Abra **http://127.0.0.1:8765/** e clique em "Entrar com o perfil TESTE-001". Para parar o servidor, use `Ctrl+C`.

Usamos a porta 8765 porque no Windows as portas 8000 e 8001 às vezes estão ocupadas. Se a 8765 também estiver, troque por outra (`runserver 8780`).

## 4. Rodar os testes

```bash
uv run python manage.py test
```

Precisa terminar com `OK` (hoje são 77 testes). Rode antes de cada `git push`.

## 5. Fluxo de trabalho no Git

Combinado para não pisarmos no trabalho uns dos outros:

```bash
git switch main
git pull                                # pegue o que os outros enviaram
git switch -c tela-documentos           # um branch por tarefa, nome curto
# ... edite, rode os testes ...
git add .
git commit -m "Melhora mensagem de documento recusado"
git push -u origin tela-documentos
```

Depois abra um **Pull Request** no GitHub (aparece um botão amarelo na página do repositório, ou use `gh pr create`). Outra pessoa do time dá uma olhada e faz o merge. Para mudanças pequenas de texto, pode mandar direto na `main`, mas faça `git pull` antes.

Se o `git pull` acusar conflito, não force nada (`--force`); chame alguém no grupo.

## 6. Regras que não podem ser quebradas

Vêm do edital; descumprir pode desclassificar o time. Detalhes no [CLAUDE.md](CLAUDE.md).

- **Nunca faça commit** de `db.sqlite3`, `.env`, senhas, chaves, arquivos enviados (`arquivos_enviados/`) ou dados pessoais reais. O `.gitignore` já bloqueia os principais; confira com `git status` antes do commit.
- **Só dados fictícios**, marcados como FICTÍCIO. Nada de CPF, nome ou endereço de pessoa real, nem o seu.
- **Antes de adicionar uma biblioteca** (`uv add nome`), confira a licença: só permissivas (MIT, BSD, Apache). **Proibido GPL, AGPL ou qualquer copyleft.** Ao adicionar, inclua a linha na tabela "Componentes de terceiros" do README.
- **Nenhum palavrão**, nem em comentário, commit ou dado de teste.
- **Tudo precisa funcionar sem JavaScript**, na largura de celular (390 px), em modo claro e escuro e pelo teclado.
- **Funcionalidade nova vem com teste** em `cadastro/tests/test_*.py`.
- **Usou IA?** Registre em [USO_DE_IA.md](USO_DE_IA.md) a ferramenta, para quê e quem revisou.
- Interface, nomes de funções e testes em português.

## 7. Onde fica cada coisa

| Quero mexer em… | Arquivo |
|---|---|
| Textos de "por que pedimos", motivos de recusa | `cadastro/dados/matriz.py` |
| Perfis TESTE-001/002/003 | `cadastro/dados/perfis.py` |
| Telas (HTML) | `cadastro/templates/cadastro/` |
| Visual (cores, layout, modo escuro) | `cadastro/static/cadastro/app.css` |
| Cronômetro, campo condicional | `cadastro/static/cadastro/app.js` |
| Regras de conferência e parecer | `cadastro/conferencia.py` |
| Validação de CPF, CEP, datas | `cadastro/validadores.py` |
| Rotas e lógica das telas | `cadastro/views.py`, `cadastro/urls.py` |
| Pesquisa com pessoas | `docs/PESQUISA.md` |
| Checklist final de entrega | `docs/CHECKLIST_ENTREGA.md` |

## 8. Comandos úteis

```bash
uv run python manage.py limpar_demo     # apaga cadastros e arquivos com mais de 24 h
```

Para começar do zero localmente, pare o servidor, apague o `db.sqlite3` e rode `migrate` de novo.

Os documentos fictícios (PNG) já estão no repositório. Só é preciso gerá-los de novo se mudar o layout ou as datas, e isso exige Chrome ou Chromium instalado:

```bash
uv run python manage.py gerar_documentos_ficticios --chromium "C:/Program Files/Google/Chrome/Application/chrome.exe"
```

Quem usa o Claude Code: o `CLAUDE.md` na raiz é lido automaticamente e explica a arquitetura, as regras e as pendências.

## 9. Problemas comuns

| Sintoma | O que fazer |
|---|---|
| `uv: command not found` / "uv não é reconhecido" | Feche e abra o terminal depois de instalar. |
| No Windows, erro de "execução de scripts desabilitada" | Use exatamente o comando de instalação acima, com `-ExecutionPolicy ByPass`. |
| `Error: That port is already in use` | Use outra porta: `runserver 8780`. |
| `no such table` ao abrir o site | Faltou `uv run python manage.py migrate`. |
| Página sem estilo (sem CSS) | Confira se está rodando com `runserver` (que serve os arquivos estáticos em modo de desenvolvimento) e não com `gunicorn`. |
| `git push` recusado (`rejected`) | Alguém enviou antes: `git pull` e depois `git push` de novo. |
| `Permission denied` / 403 no push | Você ainda não aceitou o convite de colaborador, ou falta `gh auth login`. |
