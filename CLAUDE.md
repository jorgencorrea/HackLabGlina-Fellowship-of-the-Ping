# CLAUDE.md

Protótipo da equipe **Fellowship of the Ping** (3 pessoas) para o **Hacklab Glina 2026**, desafio **D-4 · Onboarding em 5 minutos** (nível médio). Cadastro de investidor que uma pessoa sem conhecimento financeiro conclui em cerca de 5 minutos, sabendo por que cada dado é pedido, o que foi conferido automaticamente e o que depende de revisão humana.

## Prazos do hackathon

- Desenvolvimento: 28/11/2026 9h até **sexta 04/12/2026 23h59** (horário de Brasília). Meta interna: enviar até 18h de 04/12.
- Avaliação: 05 a 07/12. Resultado e premiação: 07/12, 17h, na USP.
- Mentorias coletivas online (link no grupo do WhatsApp): sáb 28/11 9–12h e 14–16h; dom 29/11 10–12h e 14–16h; seg 30/11 10–12h; qua 02/12 18–19h; qui 03/12 19–21h; sex 04/12 18–21h. Não há mentoria na terça. É proibido gravar mentorias (item 14.3).
- Edital: https://hacklabglina.com/assets/docs/Edital_Hacklab_Glina_2026.pdf (versão revisada em 27/11/2026). O edital prevalece sobre qualquer material de divulgação.

## Regras do edital que não podem ser quebradas

- **Checklist 9.2-A — descumprir qualquer item desclassifica:** repositório público; vídeo pitch (até 3 min) ou slides por link público (não listado pode, privado não); todos os links abrem sem login; **demo roda no navegador sem baixar, instalar, criar conta ou informar dados pessoais** — para o D-4 isso exige acesso de teste pronto (os botões "Entrar com o perfil TESTE-00X" e "Entrar no painel do analista"); nenhum palavrão; página do projeto completa com selo "Projeto enviado".
- **Página do projeto (9.2):** nome, resumo, link do vídeo, link do código, link da demo, detalhes (o que faz, como testar, tecnologias, testes, limitações, dados fictícios, componentes de terceiros com licenças) e **declaração de uso de IA** (ferramentas e para quê).
- **Nota mínima:** média abaixo de 12 em Relevância ou em Validação desclassifica. Critérios (0–20 cada): Impacto, Criatividade, Validação, Relevância, Apresentação. "Usar mais tecnologia, por si só, não garante nota maior."
- **Licenças (9.5, 13.5):** só componentes de terceiros com licença permissiva, declarados. **Proibido copyleft** (GPL, AGPL etc.). Confira a licença antes de adicionar qualquer dependência.
- **Originalidade (9.4, 9.6):** a solução é feita durante o evento; não reaproveitar código de projetos anteriores (vale o conhecimento, não o código).
- **IA (FAQ do site, 9.2, 9.4):** pode usar; documentar em `USO_DE_IA.md`; o time deve entender a solução e verificar os resultados.
- **Dados:** só dados fictícios, marcados FICTÍCIO. Nunca versionar dados pessoais, credenciais, `.env`, banco ou arquivos enviados.
- Desafio **D-4 precisa estar registrado no time na plataforma** (4.2). Cada integrante entra com o próprio login (13.4). Menor de idade precisa do Anexo V enviado até o prazo.
- Se premiado (top 3), os direitos patrimoniais da solução são cedidos à Glina (13.1); não premiados dão licença não exclusiva (13.1-A).

## Stack

- Python 3.12+, Django 6.1, SQLite, HTML e CSS próprios (`cadastro/static/cadastro/app.css`), um JS pequeno e **opcional** (`app.js`: cronômetro e campo condicional). Tudo precisa funcionar sem JavaScript.
- Sem API externa e sem IA na aplicação (decisão da equipe). Leitura de documentos, verificação de identidade e busca do analista são **simuladas** e declaradas como tal.
- Produção: Gunicorn + WhiteNoise. Dependências com `uv`.
- Licença do projeto: MIT.

## Comandos

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver 8765
uv run python manage.py test
uv run python manage.py limpar_demo            # apaga cadastros e arquivos com mais de 24 h
uv run python manage.py gerar_documentos_ficticios --chromium /caminho/do/chrome
```

No Windows, as portas 8000 e 8001 podem estar ocupadas; use 8765. Para testar com banco e arquivos temporários: `DJANGO_DB_PATH` e `DJANGO_MEDIA_PATH`.

Variáveis de produção: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` (com https://), `DJANGO_DB_PATH`, `DJANGO_MEDIA_PATH`, `DEMO_PERMITIR_UPLOAD` (padrão: ligado com DEBUG, desligado em produção).

## Arquitetura (app `cadastro`)

- `dados/matriz.py` — matriz de dados e documentos: por que pedimos, validação, quem confere, motivo de recusa, mensagem de reenvio. Telas, checklist e a página `/por-que-pedimos/` leem daqui.
- `dados/cep.py` — tabela de CEPs **fictícios** (99001-000 a 99005-000); sem serviço externo.
- `dados/galeria.py` — documentos de exemplo; datas relativas a hoje.
- `dados/perfis.py` — TESTE-001 (tudo confere), TESTE-002 (comprovante cortado → pendência e reenvio), TESTE-003 (endereço divergente → revisão humana).
- `validadores.py` — CPF (dígitos verificadores), CEP, nascimento (idade mínima 18), nome. Os CPFs dos perfis são **inválidos de propósito** (`CPFS_DE_DEMONSTRACAO`) para não coincidir com o de uma pessoa real.
- `conferencia.py` — núcleo: registrar/ler/receber documento, digitação manual, conferências (`OK`, `PENDENCIA` = a pessoa age, `REVISAO` = pessoa da equipe), enviar/reenviar, checklist, parecer por regras fixas, recusar, aprovar.
- `reconhecimento.py` — leitura simulada de arquivos enviados: arquivos do kit reconhecidos por SHA-256 (manifesto em `static/cadastro/documentos_ficticios/manifesto.json`); formato conferido pelos primeiros bytes (PNG, JPEG, PDF). Arquivo desconhecido → a pessoa digita → revisão humana.
- `busca.py` — "Pergunte ao cofre" por palavras-chave, cita a fonte e diz quando não entendeu.
- `compreensao.py` — 2 perguntas opcionais depois do envio ("sabe o que assinou").
- `demo.py` — cria cadastros a partir dos perfis e a fila de exemplos do analista (`exemplo_automatico=True`, fora das métricas).
- `views.py` / `urls.py` — fluxo de 8 telas (`/`, `/cadastro/2/` a `/cadastro/7/`, `/cadastro/situacao/`), analista (`/analista/`), `/documentos-de-teste/`, `/resultados/` (métricas agregadas, sem dados pessoais), imagens de documentos.
- Modelos: `Cadastro` (estados rascunho → enviado → em análise / pendência → concluído), `Documento` (versões; anteriores ficam no histórico), `Evento` (auditoria de cada mudança).

## Convenções e decisões

- Português em interface, nomes, funções e testes. Código fácil de ler; comentários curtos explicam o porquê.
- **Controle de acesso no servidor:** cada navegador recebe um `visitante` aleatório na sessão; cadastro, documento e arquivo só abrem para o mesmo visitante (404 para os outros). O painel do analista exige o papel na sessão e mostra só os cadastros do próprio navegador mais 3 exemplos.
- Nenhuma ação muda estado sem POST e CSRF.
- Depois de enviado, os dados não são editáveis; só a tela 5 reabre quando há pendência, e "Enviar o que faltava" reenvia.
- Arquivos enviados: até 5 MB, nome salvo aleatório, apagados pelo `limpar_demo`. A demo pede só documentos fictícios.
- Layout precisa funcionar em largura de celular (390 px) sem rolagem lateral, em modo claro e escuro, e com teclado.
- Toda funcionalidade nova vem com teste em `cadastro/tests/test_*.py`. Valide também no navegador com banco temporário.
- Prazos e regras do cenário são inventados: comprovante válido por 90 dias, análise em 1 dia útil, valor acima de R$ 200 mil vai para revisão humana.

## Divisão da equipe

- Coordenador (Python/Django): modelos, estados, validações, matriz, permissões, testes, deploy.
- Integrante com JavaScript: telas, progresso e cronômetro, upload, celular, modo escuro, acessibilidade; depois o vídeo.
- Terceiro integrante: textos, documentos fictícios, motivos de abandono, testes cronometrados com pessoas (`docs/PESQUISA.md`), README.

## Pendências

- [ ] Criar o repositório público no GitHub e subir o código.
- [ ] Trocar o desafio do time para **D-4** na plataforma.
- [ ] Escolher a hospedagem gratuita da demo (HTTPS, variável secreta, não "dormir" demais, disco persistente ou aceitar perda do registro) e publicar.
- [ ] Decidir se o envio de arquivos fica ligado na demo pública (`DEMO_PERMITIR_UPLOAD`).
- [ ] Perguntar no grupo do WhatsApp se há CPF de teste recomendado pela organização.
- [ ] Pesquisa com 3 a 5 pessoas: motivos de abandono e testes cronometrados (`docs/PESQUISA.md`); anotar números de `/resultados/`.
- [ ] Cada integrante revisar o código e atualizar `USO_DE_IA.md` (quem revisou o quê).
- [ ] Preencher no README: link da demo, link do vídeo, nomes da equipe, testes com pessoas.
- [ ] Vídeo de até 3 min: desafio → demo dos 3 perfis e do painel → números de validação → limites.
- [ ] Conferir `docs/CHECKLIST_ENTREGA.md` numa aba anônima antes de enviar.
- [ ] O kit tem datas fixas (comprovantes de 11/2026, válidos por 90 dias): regenerar se a demo for usada depois de fevereiro de 2027.
