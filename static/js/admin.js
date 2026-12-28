<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="csrf-token" content="{{ csrf_token() }}">
  <meta name="theme-color" content="#f7f1ff">
  <title>Painel administrativo | Beatriz Silva</title>
  <link rel="stylesheet" href="{{ url_for('static',filename='css/style.css') }}">
</head>
<body>
<header class="top admin-top">
  <a class="brand" href="/" aria-label="Beatriz Silva - página inicial"><img src="{{ url_for('static', filename='img/logo-beatriz-silva.png') }}" alt="Beatriz Silva"></a>
  <nav><a href="/">Ver site público</a><a href="#" id="logout" hidden>Sair</a></nav>
</header>
<main class="narrow" id="loginView">
  <div class="admin-intro"><span class="eyebrow">ÁREA RESTRITA</span><h1>Painel administrativo</h1><p>Gerencie os agendamentos e os horários de atendimento.</p></div>
  <form id="loginForm" class="card">
    <h2>Entrar no painel</h2>
    <label>Usuário<input id="lUser" autocomplete="username" required></label>
    <label>Senha<input id="lPass" type="password" autocomplete="current-password" required></label>
    <p id="loginErr" class="err" role="alert"></p>
    <button class="btn" type="submit">Entrar</button>
  </form>
</main>
<main id="panel" hidden>
  <div class="admin-intro"><span class="eyebrow">BEATRIZ SILVA</span><h1>Painel administrativo</h1></div>
  <div class="tabs" id="tabs"><button data-tab="bookings" class="on">Agendamentos</button><button data-tab="services">Serviços</button><button data-tab="hours">Agenda e horários</button><button data-tab="security">Segurança</button></div>
  <section id="tab-bookings"><div class="row"><label>Situação<select id="fStatus"><option value="">Todas</option><option value="pending">Pendentes</option><option value="confirmed">Confirmados</option><option value="cancelled">Cancelados</option><option value="rejected">Recusados</option></select></label><label>Data<input type="date" id="fFilterDate"></label><div><button class="btn ghost" id="refreshBookings" type="button">Atualizar</button></div></div><div class="scroll"><table><thead><tr><th>Código</th><th>Cliente</th><th>Serviço</th><th>Data</th><th>Horário</th><th>Status</th><th>Ações</th></tr></thead><tbody id="bkBody"></tbody></table></div><p id="bkMsg" class="muted small"></p></section>
  <section id="tab-services" hidden><form id="svcForm" class="card"><h3 id="svcTitle">Cadastrar serviço</h3><input type="hidden" id="sId"><label>Nome<input id="sName" maxlength="120" required></label><label>Descrição<input id="sDesc" maxlength="500"></label><div class="row"><label>Preço (R$)<input id="sPrice" type="number" min="0" step="0.01" required></label><label>Duração (minutos)<input id="sDur" type="number" min="5" max="1440" required></label></div><label class="chk"><input type="checkbox" id="sActive" checked> Disponível para agendamento</label><p id="svcErr" class="err"></p><div class="row"><button class="btn" type="submit">Salvar serviço</button><button class="btn ghost" type="button" id="svcCancel">Limpar</button></div></form><div class="scroll"><table><thead><tr><th>Serviço</th><th>Preço</th><th>Duração</th><th>Status</th><th>Ações</th></tr></thead><tbody id="svBody"></tbody></table></div></section>
  <section id="tab-hours" hidden><form id="settingsForm" class="card"><h3>Funcionamento da agenda</h3><label class="chk"><input type="checkbox" id="agendaOpen"> Receber novos agendamentos</label><label>Mensagem quando a agenda estiver fechada<input id="closedMessage" maxlength="300"></label><h3>Horários por dia</h3><div id="days" class="days"></div><p id="hoursMsg" class="err"></p><button class="btn" type="submit">Salvar configurações</button></form></section>
  <section id="tab-security" hidden><form id="passwordForm" class="card"><h3>Alterar senha administrativa</h3><label>Senha atual<input type="password" id="currentPassword" required></label><label>Nova senha (mínimo 12 caracteres)<input type="password" id="newPassword" minlength="12" required></label><label>Repita a nova senha<input type="password" id="repeatPassword" minlength="12" required></label><p id="passwordMsg" class="err"></p><button class="btn" type="submit">Alterar senha</button></form></section>
</main>
<script src="{{ url_for('static',filename='js/admin.js') }}" defer></script>
</body>
</html>
