/* ШЛЮЗ 18+ — маркировка по ФЗ-436 «О защите детей от информации, причиняющей
   вред их здоровью и развитию» (ст. 10–11): нужен не только знак «18+», но и
   описание, чего именно в произведении не для детей, плюс механизм ограничения
   доступа. Здесь: экран-шлюз ДО заставки → «Мне исполнилось 18» открывает меню,
   «Мне ещё нет 18» уводит на заглушку в мире истории (скамейка, карты таро).

   Файл ОДИН на три сборки: novella/sveta/vn → novella/sveta_stories/vn и vn2
   копируется tools/_copy_engine.py / ensure_engine() в tools/_build.py.
   Правки движка — только по слову Ивана.

   Адреса:
     ?age=1  — показать шлюз принудительно (локальный просмотр, снимки);
     ?age=2  — вести себя как на живом сайте, даже на localhost (проверки памяти);
     ?age=0  — не показывать никогда (служебное);
     localhost / 127.0.0.1 / file: — шлюз молчит сам (локальные проверки),
               на piroman99.github.io он работает всегда.
   Память: sessionStorage — спрашиваем один раз за визит (решение Ивана:
   «каждый визит, но в пределах вкладки один раз»), навсегда не запоминаем. */
(function () {
  var VN = window.VN || {};
  var KEY = 'sveta.age.en.v1';
  var qp = new URLSearchParams(location.search);
  var mode = qp.get('age');

  /* Описание «чего именно там не для детей» — своё на каждую историю
     (в «Осталась» есть выстрелы и гибель персонажа, в двух других нет).
     Считаем ДО ранних выходов: строку читает и плашка 18+ в кинозале (app.js),
     иначе тизер без описания оставался бы в служебных режимах. */
  var NOTE = 'Scenes of smoking and drinking, mentions of intimate relations.';
  var NOTES = {
    en_day: NOTE,
    en_weekend: NOTE,
    en_stayed: 'Scenes of smoking and drinking, mentions of ' +
      'intimate relations, descriptions of violence and a character’s death.'
  };
  var note = NOTES[VN.story] || NOTE;
  var title = VN.title || 'Sveta';
  var ep = VN.episode || '';
  var byline = VN.byline || 'Moscow, 1996';
  window.AGE_NOTE = note;

  if (mode === '0') return;
  var local = location.protocol === 'file:' ||
    /^(localhost|127\.0\.0\.1|\[::1\]|::1)$/.test(location.hostname);
  if (mode !== '1') {
    // ?age=2 — режим проверки: память сессии работает так же, как на сайте
    if (local && mode !== '2') return;
    try { if (sessionStorage.getItem(KEY) === 'ok') return; } catch (e) {}
  }

  /* Колода для заглушки: три карты, на каждой — шутка про возраст. */
  var CARDS = [
    { t: 'Wheel of Fortune', v: 'Fortune will turn. I promise. Just not today.' },
    { t: 'The Hermit', v: 'Come back later. In three years or so.' },
    { t: 'Three of Swords', v: 'Too early. Far too early. Even Kostya will wait.' }
  ];
  var VERDICT = ['Uh-huh. Two more.', 'And the last one.', 'The cards agree: too early. Lying? The button is below.'];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  var cardsHtml = CARDS.map(function (c, i) {
    return '<button class="agc" data-i="' + i + '" aria-label="Card">' +
      '<span class="agc-in">' +
        '<span class="agc-back" aria-hidden="true">✦</span>' +
        '<span class="agc-front"><b>' + esc(c.t) + '</b><i>' + esc(c.v) + '</i></span>' +
      '</span></button>';
  }).join('');

  var gate = document.createElement('div');
  gate.id = 'agegate';
  gate.setAttribute('role', 'dialog');
  gate.setAttribute('aria-modal', 'true');
  gate.setAttribute('aria-label', 'Age confirmation');
  gate.innerHTML =
    '<div class="ag-scroll" id="ag-main">' +
      '<div class="ag-box">' +
        '<div class="ag-badge">18+</div>' +
        '<h1 class="ag-ttl">' + esc(title) + '</h1>' +
        (ep ? '<p class="ag-ep">' + esc(ep) + '</p>' : '') +
        '<p class="ag-sub">visual novel · ' + esc(byline) + '</p>' +
        '<div class="ag-line"></div>' +
        '<p class="ag-warn">' + esc(note) + '</p>' +
        '<p class="ag-warn2">Not suitable for anyone under 18.</p>' +
        '<div class="ag-btns">' +
          '<button class="ag-yes" id="ag-yes">I am 18 or older</button>' +
          '<button class="ag-no" id="ag-no">I am not 18 yet</button>' +
        '</div>' +
        '<p class="ag-foot">18+ content rating · a work of fiction</p>' +
      '</div>' +
    '</div>' +
    '<div class="ag-scroll ag-hide" id="ag-kid">' +
      '<div class="ag-box">' +
        '<p class="ag-kicker">Well then</p>' +
        '<h2 class="ag-ttl2">Sveta went on without you</h2>' +
        '<p class="ag-kidp">Come back when you turn eighteen.<br>' +
          'Meanwhile, let’s read the cards.</p>' +
        '<div class="ag-cards">' + cardsHtml + '</div>' +
        '<p class="ag-verdict" id="ag-verdict">The cards are waiting. Draw any one.</p>' +
        '<button class="ag-back" id="ag-back">I tapped the wrong thing — I am 18 already</button>' +
      '</div>' +
    '</div>';

  document.documentElement.classList.add('age-lock');
  document.body.appendChild(gate);

  var main = gate.querySelector('#ag-main');
  var kid = gate.querySelector('#ag-kid');
  var verdict = gate.querySelector('#ag-verdict');
  var flipped = 0;

  function close() {
    gate.classList.add('ag-off');
    document.documentElement.classList.remove('age-lock');
    setTimeout(function () { if (gate.parentNode) gate.parentNode.removeChild(gate); }, 420);
  }

  gate.querySelector('#ag-yes').addEventListener('click', function () {
    try { sessionStorage.setItem(KEY, 'ok'); } catch (e) {}
    close();
  });

  gate.querySelector('#ag-no').addEventListener('click', function () {
    main.classList.add('ag-hide');
    kid.classList.remove('ag-hide');
    kid.scrollTop = 0;
  });

  gate.querySelector('#ag-back').addEventListener('click', function () {
    kid.classList.add('ag-hide');
    main.classList.remove('ag-hide');
    main.scrollTop = 0;
  });

  gate.querySelector('#ag-kid').addEventListener('click', function (ev) {
    var card = ev.target.closest ? ev.target.closest('.agc') : null;
    if (!card || card.classList.contains('flip')) return;
    card.classList.add('flip');
    flipped++;
    verdict.textContent = VERDICT[Math.min(flipped, VERDICT.length) - 1];
  });
})();
