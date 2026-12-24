const byId = id => document.getElementById(id);
const form = byId('offer');
const number = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 1 });
const rub = value => number.format(value) + ' ₽';
let revision = 0;

async function request(path, data, method = 'GET') {
  const options = { method };
  if (data) {
    options.method = 'POST';
    options.headers = { 'Content-Type': 'application/json' };
    options.body = JSON.stringify(data);
  }
  const response = await fetch('/api/' + path, options);
  if (!response.ok) {
    const body = await response.json();
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Проверьте поля формы.');
  }
  return response.json();
}

function showError(error) {
  byId('error').textContent = error.message;
  byId('error').hidden = false;
}

function readOffer() {
  const data = Object.fromEntries(new FormData(form));
  for (const key of ['rooms', 'metro_min', 'area_m2', 'rent_rub']) {
    data[key] = Number(data[key]);
  }
  return data;
}

function drawBars(rows, district) {
  const max = Math.max(...rows.map(item => item.estimate));
  byId('bars').innerHTML = rows.map(item => {
    const width = item.estimate ? item.estimate / max * 100 : 0;
    const selected = item.district === district ? 'chosen' : '';
    const value = item.estimate ? rub(item.estimate) : 'Мало данных';
    return `<div class="bar ${selected}" title="Аналогов: ${item.count}">
      <span>${item.district}</span>
      <div class="track"><div style="width:${width}%"></div></div>
      <b>${value}</b>
    </div>`;
  }).join('');
}

function drawTable(peers, offer) {
  byId('list').hidden = false;
  byId('list').querySelector('summary').textContent = 'Похожие объявления · ' + peers.length;
  byId('rows').innerHTML = peers.map(item => `<tr>
    <td>${item.id}</td>
    <td>${offer.district}</td>
    <td>${offer.rooms === 0 ? 'Студия' : offer.rooms}</td>
    <td>${item.area} м²</td>
    <td>${item.floor} из ${item.floors}</td>
    <td>${item.metro} мин</td>
    <td>${rub(item.price)}</td>
  </tr>`).join('');
}

async function convert(price) {
  const output = byId('conversion');
  output.hidden = false;
  output.textContent = 'Загружаем курсы…';
  try {
    const data = await request('rates');
    const usd = Math.round(price / data.rates.USD);
    const eur = Math.round(price / data.rates.EUR);
    output.innerHTML = `Оценка ≈ ${usd} $ или ${eur} € ·
      <a href="https://www.cbr-xml-daily.ru/" target="_blank" rel="noopener">Курс на ${data.date}</a>`;
  } catch {
    output.textContent = 'Не удалось получить курс. Оценка в рублях доступна.';
  }
}

async function saveOffer(offer, button) {
  button.disabled = true;
  try {
    await request('history', offer);
    button.textContent = 'Сохранено ✓';
  } catch (error) {
    button.disabled = false;
    showError(error);
  }
}

function drawResult(data, offer) {
  const box = byId('result');
  byId('list').hidden = true;
  if (!data.estimate) {
    box.innerHTML = `<h2>Пока мало данных</h2>
      <p>Найдено аналогов: ${data.count}. Для оценки нужно хотя бы 10.
      Проверьте площадь и число комнат или сравните другие районы.</p>`;
    return;
  }

  let description = 'Цена совпадает с медианой';
  if (data.difference !== 0) {
    const direction = data.difference > 0 ? 'выше' : 'ниже';
    description = 'На ' + rub(Math.abs(data.difference)) + ' ' + direction +
      ' медианы (' + number.format(Math.abs(data.percent)) + '%)';
  }
  box.innerHTML = `
    <div class="between">
      <h2>Оценка аренды</h2>
      <span class="hint">Аналогов: ${data.count}</span>
    </div>
    <div class="amount">${rub(data.estimate)} <small>/ месяц</small></div>
    <div class="notice ${data.warning ? 'warn' : ''}">${description}</div>
    <p class="hint">Средние 50% цен: ${rub(data.low)} — ${rub(data.high)}</p>
    ${data.warning ? '<p class="hint">Возможна переплата. Проверьте, что входит в цену.</p>' : ''}
    <div class="between actions">
      <button id="convert">В долларах и евро</button>
      <button id="save">Сохранить</button>
    </div>
    <p id="conversion" hidden></p>`;
  byId('convert').onclick = () => convert(data.estimate);
  byId('save').onclick = event => saveOffer(offer, event.currentTarget);
  drawTable(data.peers, offer);
}

function invalidate() {
  revision++;
  byId('result').textContent = 'Параметры изменились. Нажмите «Оценить квартиру».';
  byId('bars').textContent = 'Ожидаем расчёт';
  byId('list').hidden = true;
  byId('error').hidden = true;
}

async function calculate(scroll) {
  const current = ++revision;
  const offer = readOffer();
  byId('error').hidden = true;
  try {
    const [estimate, districts] = await Promise.all([
      request('estimate', offer),
      request('districts', offer)
    ]);
    if (current !== revision) return;
    drawResult(estimate, offer);
    drawBars(districts, offer.district);
    if (scroll && window.innerWidth <= 800) {
      byId('result').scrollIntoView({ behavior: 'smooth' });
    }
  } catch (error) {
    if (current === revision) showError(error);
  }
}

function switchView(history) {
  byId('calculator').hidden = history;
  byId('history').hidden = !history;
  byId('saved').classList.toggle('active', history);
  byId('home').classList.toggle('active', !history);
  byId('error').hidden = true;
}

function loadRecord(record) {
  for (const name of Object.keys(readOffer())) {
    form.elements.namedItem(name).value = String(record[name]);
  }
  switchView(false);
  invalidate();
  calculate(false);
}

function recordCard(record) {
  const card = document.createElement('article');
  const type = record.rooms ? record.rooms + '-комн.' : 'Студия';
  card.innerHTML = `
    <div class="between">
      <h2>${record.district} · ${type} · ${record.area_m2} м²</h2>
      <span class="muted">${record.created}</span>
    </div>
    <p>Цена: ${rub(record.rent_rub)} · Оценка: ${rub(record.estimate)} · Аналогов: ${record.count}</p>
    <button>Открыть</button><button>Удалить</button>`;
  const [open, remove] = card.querySelectorAll('button');
  open.onclick = () => loadRecord(record);
  remove.onclick = async () => {
    if (!confirm('Удалить этот расчёт из истории?')) return;
    try {
      await request('history/' + record.id, null, 'DELETE');
      await showHistory();
    } catch (error) {
      showError(error);
    }
  };
  return card;
}

async function showHistory() {
  switchView(true);
  const container = byId('records');
  container.textContent = 'Загрузка…';
  try {
    const records = await request('history');
    container.replaceChildren(...records.map(recordCard));
    if (!records.length) container.textContent = 'Сохранённых оценок пока нет.';
  } catch (error) {
    showError(error);
  }
}

byId('home').onclick = () => switchView(false);
byId('saved').onclick = showHistory;
form.oninput = invalidate;
form.onsubmit = event => {
  event.preventDefault();
  calculate(true);
};
calculate(false);
