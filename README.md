# Onboarding em 5 minutos — Hacklab Glina 2026 (desafio D-4)

Protótipo de cadastro de investidor que uma pessoa sem conhecimento financeiro conclui em cerca de 5 minutos, entendendo **por que** cada dado é pedido, **o que** foi conferido automaticamente e **o que** depende de uma pessoa da equipe.

> **Tudo é FICTÍCIO.** A "Estrutura Horizonte", os perfis, os CEPs, os documentos e as regras foram inventados para esta demonstração. Não descrevem a Glina nem um produto real. Os documentos podem ser enviados como arquivo (use o [kit de documentos fictícios](cadastro/static/cadastro/documentos_ficticios/)) ou escolhidos numa galeria de exemplos.

- **Demo:** _(link público — preencher após a publicação)_
- **Vídeo pitch:** _(link — preencher)_

## O que a solução faz

| Requisito do enunciado | Onde está |
|---|---|
| Fluxo de ponta a ponta em até 8 telas | Início → Seus dados → Endereço → Origem do dinheiro → Documentos → Termos → Revisão → Situação |
| Progresso visível e tempo estimado | Barra "Etapa N de 8 · cerca de X min", cronômetro e tempo total até o envio |
| Motivo de cada dado em uma frase | "Por que pedimos" em cada campo e a página [/por-que-pedimos/](cadastro/dados/matriz.py) |
| Validações reais e tratamento de erro | CPF (dígitos verificadores), CEP (tabela fictícia), datas (futuro, idade mínima), mensagens que dizem o problema e como corrigir |
| Documento rejeitado: o que houve, o que fazer, como reenviar | Ilegível, vencido ou recusado pelo analista → pendência com motivo e botão de reenvio; versões antigas ficam no histórico |
| Separação automático × humano, para usuário e analista | Tela de situação ("Conferido automaticamente" / "Com uma pessoa da equipe" / "Você precisa agir") e tabela "Quem resolve" no painel |
| Caminhos de exceção com perfis fictícios | TESTE-001 (tudo certo), TESTE-002 (comprovante cortado), TESTE-003 (endereço divergente); a galeria tem ainda identidade borrada e comprovante vencido |
| Nível médio: leitura com confirmação | Leitura **simulada** (sem OCR e sem IA): os arquivos do kit fictício são reconhecidos pela impressão digital (SHA-256) e devolvem os dados impressos neles; a pessoa confirma antes de seguir. Arquivo desconhecido: a pessoa digita os dados e o documento vai para revisão humana |
| Envio de arquivos | PNG, JPG ou PDF até 5 MB, conferidos pelo conteúdo (não só pela extensão); nome salvo aleatório; só o dono abre; apagados na limpeza diária. Avisa quando o arquivo é de outro tipo (comprovante enviado como identidade) |
| Nível médio: verificação simulada | "Verificação na base (SIMULADA)" em [conferencia.py](cadastro/conferencia.py) |
| Nível médio: cofre de documentos | Tipo identificado, campos extraídos, versões, checklist do que falta, está ilegível, foi recusado ou venceu |
| Nível médio: busca em linguagem natural | "Pergunte ao cofre" — por palavras-chave, **sem IA**; cita a fonte e diz quando não entendeu |
| Nível médio: painel do analista | Fila, parecer sugerido por regras fixas, aprovar, recusar documento com motivo, histórico (auditoria) |
| Saber o que assinou | Resumo dos termos em 3 pontos + teste rápido de 2 perguntas; resultados agregados em `/resultados/` |
| Acesso de teste pronto (edital, item 9.2-A d) | Botões "Entrar com o perfil TESTE-00X" e "Entrar no painel do analista", sem conta e sem dados pessoais |

## Como testar (avaliador)

1. Abra a demo, baixe o **kit de documentos de teste** (link na página inicial) e clique em **Entrar com o perfil TESTE-001**. Em cada tela, clique em Continuar; na tela de documentos, envie os arquivos `TESTE-001_...png` e confirme os dados lidos. Se preferir não baixar nada, use "Ou usar um arquivo de exemplo".
2. Repita com **TESTE-002**: o comprovante cortado é recusado; envie o comprovante legível. Teste também esquecer um documento: o cadastro fica com pendência, e "Resolver agora" leva de volta para anexar e concluir.
3. Repita com **TESTE-003**: o cadastro vai para revisão humana por divergência de endereço.
4. Volte ao início e clique em **Entrar no painel do analista**. Pergunte ao cofre, por exemplo, "qual o endereço do TESTE-003?". Abra um cadastro, recuse um documento e use "Ver como o investidor vê este cadastro".

## Rodar no seu computador

Requer [uv](https://docs.astral.sh/uv/). Para a equipe: instalação passo a passo, fluxo de Git e regras em [CONTRIBUINDO.md](CONTRIBUINDO.md).

```bash
uv sync
uv run python manage.py migrate
uv run python manage.py runserver 8765
```

Abra http://127.0.0.1:8765/. Testes automatizados:

```bash
uv run python manage.py test
```

## Publicação

Variáveis de ambiente: `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` (longa e aleatória), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` (com `https://`), e opcionalmente `DJANGO_DB_PATH`.

```bash
uv run python manage.py collectstatic --noinput
uv run python manage.py migrate
uv run gunicorn config.wsgi --bind 0.0.0.0:$PORT
```

Rode `uv run python manage.py limpar_demo` uma vez por dia (apaga cadastros e arquivos enviados com mais de 24 horas).

O envio de arquivos fica **desligado** em produção, a menos que `DEMO_PERMITIR_UPLOAD=1`; arquivos vão para `DJANGO_MEDIA_PATH`. Com ele desligado, a tela de documentos usa só a galeria de exemplos.

O kit tem datas de emissão fixas (comprovantes de novembro de 2026, válidos por 90 dias). Para gerar de novo: `uv run python manage.py gerar_documentos_ficticios --chromium /caminho/do/chrome`.

## Tecnologias

Python 3.12+, Django 6.1, SQLite, HTML e CSS próprios, um arquivo pequeno de JavaScript opcional (cronômetro e campo condicional). Tudo funciona sem JavaScript.

## Testes realizados

- **Automatizados:** 77 testes em `cadastro/tests/` — validadores, conferências, os três caminhos completos pelas telas, envio de arquivos (kit, ilegível, tipo trocado, desconhecido, formato e tamanho), documento esquecido e anexado depois, controle de acesso no servidor (outro navegador não abre cadastro nem documento alheio, nem pela URL), busca, teste de compreensão, métricas e limpeza.
- **No navegador (Chromium/Playwright):** os três perfis e o painel em largura de celular (390 px) e de computador, modo claro e escuro, sem rolagem lateral nem erros de JavaScript.
- **Com pessoas:** _(preencher — ver [docs/PESQUISA.md](docs/PESQUISA.md))_

## Limitações

- Não há OCR nem IA: a leitura de documentos e a verificação de identidade são **simuladas**, e a busca do cofre usa palavras-chave.
- A demo pública pode receber arquivos de qualquer pessoa; por isso o texto pede só documentos fictícios, os arquivos ficam no máximo 24 horas e o envio pode ser desligado por variável de ambiente.
- O "analista" da demo vê só os cadastros do próprio navegador mais três exemplos; não há contas de equipe.
- Os CPFs dos perfis são fictícios e **inválidos de propósito** (falham nos dígitos verificadores), para não coincidir com o de uma pessoa real. Pendente: confirmar com a organização se há CPF de teste recomendado.
- Prazos (90 dias para o comprovante, 1 dia útil de análise) e a regra dos R$ 200 mil são inventados.

## Dados fictícios

Perfis em [cadastro/dados/perfis.py](cadastro/dados/perfis.py), documentos em [cadastro/dados/galeria.py](cadastro/dados/galeria.py) (imagens geradas em SVG com a marca "FICTÍCIO"), CEPs em [cadastro/dados/cep.py](cadastro/dados/cep.py) e a matriz de dados em [cadastro/dados/matriz.py](cadastro/dados/matriz.py).

## Componentes de terceiros

| Componente | Versão | Licença |
|---|---|---|
| Django | 6.1.3 | BSD-3-Clause |
| asgiref | 3.13.0 | BSD-3-Clause |
| sqlparse | 0.6.1 | BSD |
| gunicorn | 27.0.1 | MIT |
| WhiteNoise | 6.12.0 | MIT |
| tzdata (só no Windows) | 2026.6 | Apache-2.0 |

Nenhum componente com licença copyleft (edital, itens 9.5 e 13.5).

## Uso de inteligência artificial

Ver [USO_DE_IA.md](USO_DE_IA.md).

## Equipe

Fellowship of the Ping — _(nomes)_

## Licença

[MIT](LICENSE).
