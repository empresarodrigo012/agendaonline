# Beatriz Silva — agenda online (Flask + SQLite)

Sistema com backend real: os pedidos feitos pelas clientes são gravados no servidor; o painel administrativo lista os mesmos pedidos; confirmar/cancelar atualiza o estado no servidor; ao confirmar, o painel abre o WhatsApp da cliente com uma mensagem pronta para envio manual.

## Rodar localmente

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Defina as variáveis de ambiente (PowerShell):

```powershell
$env:SECRET_KEY="uma-chave-longa-e-aleatoria"
$env:ADMIN_USERNAME="admin"
$env:ADMIN_PASSWORD="Glow@2026!"
$env:BUSINESS_WHATSAPP="5575988930919"
$env:COOKIE_SECURE="0"
python -m flask --app app run
```

Acesse `http://127.0.0.1:5000` e o painel em `http://127.0.0.1:5000/admin`.

Se não definir `ADMIN_USERNAME` e `ADMIN_PASSWORD`, os valores iniciais são `admin` e `Glow@2026!`. Troque a senha no painel antes de usar com clientes.

## Publicar no Render

- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app`
- Environment: `SECRET_KEY` (gere um segredo longo), `ADMIN_USERNAME`, `ADMIN_PASSWORD` (mínimo 10 caracteres), `BUSINESS_WHATSAPP=5575988930919` e `COOKIE_SECURE=1`.
- `ADMIN_PASSWORD` deve ser configurada no painel do Render como variável secreta; não coloque senha real no GitHub.

### Persistência no Render

A configuração SQLite está pronta, mas o disco do serviço gratuito do Render é efêmero: arquivos do SQLite podem ser apagados em reinicializações ou novos deploys. É adequado para testar o fluxo, não para vender/operar com dados reais. Para produção, conecte um armazenamento persistente (por exemplo, disco persistente em plano compatível ou PostgreSQL gerenciado) antes de receber clientes.

## Acesso administrativo

- Endereço: `/admin`
- Usuário inicial: `admin` (ou o valor definido em `ADMIN_USERNAME`)
- Senha inicial: `Glow@2026!` (ou o valor definido em `ADMIN_PASSWORD`)

A senha é armazenada no banco somente como hash seguro, não em texto puro. Para alterá-la, entre no painel → Segurança → Alterar senha. O formulário valida a senha atual e exige 12 caracteres na nova senha. Também é possível alterar via comando `flask set-admin-password` em um terminal com acesso ao servidor.

## Fluxo

1. A cliente solicita serviço/data/horário. O backend verifica a disponibilidade e grava o pedido como pendente.
2. O pedido aparece no painel administrativo. Pedidos pendentes seguram o horário por 20 minutos.
3. Ao confirmar, o backend muda o status para `confirmed` e o horário fica indisponível. Em seguida, o navegador do painel abre o WhatsApp da cliente com texto pronto; a responsável só precisa apertar Enviar.
4. Ao cancelar ou recusar, o status muda e o horário é liberado.

O primeiro pedido também oferece um link para abrir o WhatsApp do Beatriz Silva com os dados da solicitação, mas o registro já foi gravado no servidor antes disso.

## Observações

- O painel tem login no servidor, sessão protegida, hash de senha, token CSRF e cabeçalhos de segurança.
- O número comercial está configurado como `55 + 75 98893-0919`. Para trocar, altere `BUSINESS_WHATSAPP` no Render.
- Cadastre os serviços no painel antes de divulgar o link.
- Horários padrão: segunda a sexta 09h–18h, sábado 09h–16h, domingo fechado. Ajuste em Agenda e horários.
