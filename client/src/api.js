export const STATUS_LABELS = { new: 'Принят', cooking: 'Готовим', ready: 'Готов к выдаче', completed: 'Завершён', cancelled: 'Отменён' };
const PRICE_FIELDS = { 25: 'price', 30: 'price_30', 35: 'price_35' };

export function money(value) { return Number(value).toLocaleString('ru-RU') + ' ₽'; }

// Показываем предварительную цену. Итог заказа вернёт сервер.
export function pizzaPrice(pizza, size, secondPizza = null) {
  const field = PRICE_FIELDS[size];
  const price = pizza[field];
  return secondPizza ? Math.ceil((price + secondPizza[field]) / 2) : price;
}

// Витрина и админка используют одну функцию для HTTP-запросов и сообщений об ошибках.
export async function api(path, method = 'GET', body = null) {
  let response;
  try {
    response = await fetch('/api' + path, {
      method,
      headers: body ? { 'Content-Type': 'application/json' } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Сервер недоступен. Запусти FastAPI на 127.0.0.1:8000 и повтори запрос.');
  }
  // У ответа 204 нет тела, его не нужно разбирать как JSON.
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok) {
    const message = Array.isArray(data.detail)
      ? data.detail.map(error => error.loc.slice(1).join('.') + ': ' + error.msg).join('; ')
      : data.detail;
    throw new Error(message || 'Не удалось выполнить запрос');
  }
  return data;
}

export function readSaved(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
export function saveLocal(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* Без localStorage сайт продолжает работать. */ }
}
