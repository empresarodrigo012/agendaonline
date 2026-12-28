<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="csrf-token" content="{{ csrf_token() }}">
  <meta name="theme-color" content="#f7f1ff">
  <meta name="description" content="Agende seu horário de maquiagem com Beatriz Silva.">
  <title>Beatriz Silva | Maquiagem e Elegância</title>
  <link rel="stylesheet" href="{{ url_for('static',filename='css/style.css') }}">
</head>
<body>
<header class="top">
  <a class="brand" href="/" aria-label="Beatriz Silva - página inicial">
    <img src="{{ url_for('static', filename='img/logo-beatriz-silva.png') }}" alt="Beatriz Silva — Maquiagem e Elegância">
  </a>
  <nav>
    <a href="#servicos">Serviços</a>
    <a href="#agendar">Agendar</a>
    <a href="/admin">Área administrativa</a>
  </nav>
</header>

<section class="hero">
  <div class="hero-copy">
    <span class="eyebrow">MAQUIAGEM & ELEGÂNCIA</span>
    <h1>Realce sua beleza em cada ocasião.</h1>
    <p>Um atendimento pensado para você se sentir confiante, especial e ainda mais bonita. Escolha seu serviço e encontre o melhor horário.</p>
    <a class="btn" href="#agendar">Agendar meu horário</a>
  </div>
  <div class="hero-photo-wrap">
    <div class="hero-photo-frame">
      <img class="hero-photo" src="{{ url_for('static', filename='img/beatriz-silva.webp') }}" alt="Beatriz Silva, maquiadora">
    </div>
    <span class="photo-caption">Beatriz Silva · Makeup artist</span>
  </div>
</section>

<main>
  <section id="servicos">
    <div class="section-heading">
      <span class="eyebrow">CUIDADO EM CADA DETALHE</span>
      <h2>Serviços</h2>
      <p>Confira as opções disponíveis e escolha a que combina com seu momento.</p>
    </div>
    <div id="svcGrid" class="grid"><p class="muted">Carregando serviços…</p></div>
  </section>

  <section id="agendar" class="booking-section">
    <div class="section-heading">
      <span class="eyebrow">SEU MOMENTO ESPECIAL</span>
      <h2>Agende seu horário</h2>
      <p>Selecione o serviço, a data e um dos horários disponíveis.</p>
    </div>
    <div id="closedNotice" class="card" hidden></div>
    <form id="bookForm" class="card booking-card" novalidate>
      <label>Serviço<select id="fService" required><option value="">Carregando…</option></select></label>
      <label>Data<input type="date" id="fDate" required></label>
      <div><span class="lbl">Horários disponíveis</span><div id="slots" class="slots"><p class="muted">Escolha o serviço e a data.</p></div></div>
      <label>Nome completo<input id="fName" maxlength="120" autocomplete="name" required></label>
      <label>Telefone com DDD<input id="fPhone" inputmode="tel" maxlength="16" placeholder="(00) 00000-0000" required></label>
      <p id="formErr" class="err" role="alert"></p>
      <button class="btn" type="submit">Solicitar agendamento</button>
      <p class="muted small">Sua solicitação ficará aguardando a confirmação de Beatriz Silva.</p>
    </form>
    <div id="confirm" class="card conf" hidden></div>
  </section>
</main>
<footer>
  <img src="{{ url_for('static', filename='img/logo-beatriz-silva.png') }}" alt="" class="footer-logo">
  <span>Beatriz Silva · Maquiagem e Elegância</span>
</footer>
<script src="{{ url_for('static',filename='js/public.js') }}" defer></script>
</body>
</html>
