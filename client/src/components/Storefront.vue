<template>
  <header class="header wrap">
    <a class="brand" href="/" aria-label="Crosta — главная">crosta<span>.</span></a>
    <nav aria-label="Навигация"><a href="#menu">Меню</a><button class="text-button" @click="openTracking">Мой заказ</button></nav>
    <button class="cart-button" :aria-label="'Корзина, позиций: ' + cartCount" @click="$refs.cart.open()">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M5 7h14l1 14H4L5 7Z"/><path d="M8 8V6a4 4 0 0 1 8 0v2"/></svg><span>Корзина</span><b>{{ cartCount }}</b>
    </button>
  </header>

  <main>
    <section class="featured wrap" aria-labelledby="featured-title">
      <div class="featured-copy"><span class="featured-label">ИЗ НАШЕГО МЕНЮ</span><h1 id="featured-title">Маргарита</h1><p>Моцарелла, томатный соус<br>и свежий базилик.</p><a href="#menu" class="featured-link">Выбрать пиццу <span>→</span></a></div>
      <img src="/img/margherita.jpg" alt="Маргарита с моцареллой и базиликом" width="400" height="400" fetchpriority="high">
      <div class="featured-detail"><span>На тонком тесте</span><p>25, 30 или 35 см</p><strong v-if="featuredPizza">от {{ money(featuredPrice) }}</strong></div>
    </section>

    <section class="menu wrap" id="menu" aria-labelledby="menu-title">
      <div class="section-title"><div><h2 id="menu-title">Пицца</h2><p>Размер выбираешь ты. Хорошее тесто — с нас.</p></div><label class="search"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/></svg><input v-model="search" type="search" maxlength="80" placeholder="Поиск по меню" aria-label="Поиск пиццы"></label></div>
      <div class="menu-toolbar"><div class="filters" role="group" aria-label="Категории пиццы"><button v-for="filter in filters" :key="filter.value" :class="{active: selectedFilter === filter.value}" :aria-pressed="selectedFilter === filter.value" @click="selectedFilter = filter.value">{{ filter.label }}</button></div><span class="menu-count">{{ visiblePizzas.length + Number(showHalves) }} в меню</span></div>
      <div v-if="loading && !visiblePizzas.length" class="notice" role="status">Загрузка меню…</div>
      <div v-else-if="menuError" class="notice" role="alert"><p>{{ menuError }}</p><button class="button dark" @click="loadCatalog">Повторить загрузку →</button></div>
      <p v-else-if="!visiblePizzas.length && !showHalves" class="notice">Ничего не нашлось. Попробуй другую категорию или название.</p>
      <div class="pizza-grid" :aria-busy="loading">
        <PizzaCard v-for="pizza in visiblePizzas" :key="pizza.id" :pizza="pizza" @add="addToCart" />
        <TwoHalves v-if="showHalves" :pizzas="catalog" @add="addToCart" />
      </div>
    </section>

    <section class="order-info wrap"><div><h2>Как заказать</h2><p>Выбери размер, добавь пиццу в корзину и укажи контакты. Номер заказа и его статус появятся в разделе «Мой заказ».</p></div><div><h2>Об этом проекте</h2><p>Учебная пиццерия. Заказы сохраняются локально для демонстрации. Оплата и настоящая доставка не подключены.</p></div></section>
  </main>
  <footer class="footer"><div class="wrap"><a class="brand" href="/">crosta<span>.</span></a><span>Учебный проект, 2026</span><a href="/admin.html">Управление заказами и меню →</a></div></footer>

  <AppDialog ref="cart" title="Корзина" drawer>
    <div v-if="!cartRows.length" class="empty-state"><h3>Корзина пока пуста</h3><p>Добавь пиццу из меню.</p></div>
    <article v-for="item in cartRows" :key="cartKey(item)" class="cart-item">
      <PizzaHalvesImage v-if="item.secondPizza" class="cart-split" :left="item.pizza.image" :right="item.secondPizza.image" />
      <img v-else :src="'/img/' + item.pizza.image" alt="" width="90" height="90">
      <div class="cart-item-info">
        <h3>{{ item.name }}</h3>
        <p>{{ item.size }} см · {{ item.secondPizza ? item.pizza.name + ' / ' + item.secondPizza.name : 'тонкое тесто' }}</p>
        <div class="cart-item-bottom">
          <div class="quantity">
            <button :aria-label="'Уменьшить: ' + item.name + ', ' + item.size + ' см'" @click="changeQuantity(item, -1)">−</button>
            <span>{{ item.quantity }}</span>
            <button :aria-label="'Увеличить: ' + item.name + ', ' + item.size + ' см'" @click="changeQuantity(item, 1)">+</button>
          </div>
          <strong>{{ money(item.unitPrice * item.quantity) }}</strong>
        </div>
      </div>
    </article>
    <div class="total-line"><span>Итого</span><strong>{{ money(total) }}</strong></div>
    <button class="button green full" :disabled="!cartRows.length || submitting" @click="openCheckout">Оформить заказ <span>→</span></button>
    <p class="fine-print">Учебный заказ без оплаты.</p>
  </AppDialog>

  <AppDialog ref="checkout" title="Оформление заказа">
    <form @submit.prevent="submitOrder">
      <div class="form-row"><label>Имя<input v-model.trim="customer.name" autocomplete="given-name" minlength="2" maxlength="80" placeholder="Твоё имя" required></label><label>Телефон<input v-model.trim="customer.phone" type="tel" autocomplete="tel" placeholder="+7 999 123-45-67" minlength="10" maxlength="25" pattern="\+?[0-9 ()\-]+" required></label></div>
      <fieldset class="delivery-choice"><legend>Как получить заказ</legend><label><input v-model="customer.type" type="radio" value="pickup">Самовывоз</label><label><input v-model="customer.type" type="radio" value="delivery">Доставка</label></fieldset>
      <label v-if="customer.type === 'delivery'">Адрес доставки<input v-model.trim="customer.address" autocomplete="street-address" placeholder="Улица, дом, квартира" minlength="8" maxlength="250" required></label>
      <label>Комментарий <span class="muted">/ необязательно</span><textarea v-model.trim="customer.comment" rows="2" maxlength="500" placeholder="Комментарий к заказу"></textarea></label>
      <div class="checkout-summary"><span>{{ cartCount }} шт. в заказе</span><strong>{{ money(total) }}</strong></div>
      <p v-if="orderError" class="form-error" role="alert">{{ orderError }}</p>
      <button class="button green full" :disabled="submitting || !cart.length">{{ submitting ? 'Сохраняем заказ…' : 'Подтвердить заказ →' }}</button>
      <p class="fine-print">Заказ сохранится в учебной базе.<br>Реальная оплата и доставка не выполняются.</p>
    </form>
  </AppDialog>

  <AppDialog ref="tracking" title="Мой заказ">
    <form class="track-form" @submit.prevent="loadOrder"><label>Номер заказа<input v-model="orderNumber" type="number" min="1" step="1" placeholder="Например, 12" required></label><button class="button dark" :disabled="trackingLoading">Проверить →</button></form>
    <p v-if="trackError" class="form-error" role="alert">{{ trackError }}</p>
    <template v-if="order">
      <div class="order-receipt"><span class="receipt-caption">{{ orderCreated ? 'ЗАКАЗ СОХРАНЁН' : 'ЗАКАЗ' }}</span><h3>№ {{ String(order.id).padStart(4, '0') }}<span class="status" :class="'status-' + order.status">{{ labels[order.status] }}</span></h3><p>{{ order.customer_name }}, {{ order.order_type === 'pickup' ? 'самовывоз' : 'доставка: ' + order.address }}</p></div>
      <p v-if="order.status === 'cancelled'" class="cancelled-note">Заказ отменён.</p>
      <div v-else class="order-progress"><span v-for="(status, index) in progress" :key="status" :class="{done: index <= progress.indexOf(order.status)}"><b>{{ index + 1 }}</b>{{ labels[status] }}</span></div>
      <ul class="receipt-items"><li v-for="(item, index) in order.items" :key="index"><span>{{ item.name }}<small>{{ item.size }} см × {{ item.quantity }}</small></span><b>{{ money(item.unit_price * item.quantity) }}</b></li></ul>
      <div class="total-line"><span>Итого</span><strong>{{ money(order.total) }}</strong></div>
      <p class="fine-print">Сохрани номер заказа. Чтобы обновить статус, нажми «Проверить».</p>
    </template>
  </AppDialog>
  <div class="toast" :class="{visible: toast}" role="status">{{ toast }}</div>
</template>

<script>
import AppDialog from './AppDialog.vue';
import PizzaCard from './PizzaCard.vue';
import PizzaHalvesImage from './PizzaHalvesImage.vue';
import TwoHalves from './TwoHalves.vue';
import { api, money, pizzaPrice, readSaved, saveLocal, STATUS_LABELS } from '../api';

// Ключ отличает позиции по вкусам и размеру, даже если название одинаковое.
function cartKey(item) {
  return [item.pizza_id, item.second_pizza_id ?? '', item.size].join('-');
}

export default {
  components: { AppDialog, PizzaCard, PizzaHalvesImage, TwoHalves },
  data() {
    const saved = readSaved('crosta-cart', []);
    return {
      catalog: [], selectedFilter: 'all', search: '', loading: true, menuError: '',
      filters: [{value:'all',label:'Все'},{value:'meat',label:'Мясные'},{value:'vegetarian',label:'Без мяса'},{value:'spicy',label:'Острые'}],
      cart: Array.isArray(saved) ? saved.filter(item => item && Number.isInteger(item.pizza_id)
        && (item.second_pizza_id == null || (Number.isInteger(item.second_pizza_id) && item.second_pizza_id !== item.pizza_id))
        && [25, 30, 35].includes(item.size) && Number.isInteger(item.quantity)
        && item.quantity >= 1 && item.quantity <= 20).slice(0, 20) : [],
      customer: {name:'',phone:'',type:'pickup',address:'',comment:''}, submitting: false, orderError: '',
      orderNumber: readSaved('crosta-last-order', ''), order: null, orderCreated: false, trackingLoading: false, trackError: '',
      labels: STATUS_LABELS, progress: ['new','cooking','ready','completed'], toast: '', toastTimer: null,
    };
  },
  computed: {
    // Каталог уже загружен, поэтому поиск и фильтры работают с массивом в браузере.
    visiblePizzas() {
      const text = this.search.trim().toLowerCase();
      return this.catalog.filter(pizza => {
        if (this.selectedFilter === 'spicy' && !pizza.spicy) return false;
        if (this.selectedFilter === 'meat' && pizza.category !== 'meat') return false;
        if (this.selectedFilter === 'vegetarian' && pizza.category !== 'vegetarian') return false;
        const description = pizza.name + ' ' + pizza.description;
        return description.toLowerCase().includes(text);
      });
    },
    featuredPizza() { return this.catalog.find(pizza => pizza.image === 'margherita.jpg'); },
    featuredPrice() {
      const pizza = this.featuredPizza;
      return Math.min(pizza.price, pizza.price_30, pizza.price_35);
    },
    showHalves() {
      const query = this.search.trim().toLowerCase();
      return !this.menuError && this.selectedFilter === 'all' && this.catalog.length >= 2
        && ('две половинки'.includes(query) || 'двойная пицца'.includes(query));
    },
    // По ID из корзины подставляем названия, фото и цены из меню для экрана.
    cartRows() {
      return this.cart.map(item => {
        const pizza = this.catalog.find(pizza => pizza.id === item.pizza_id);
        const secondPizza = this.catalog.find(pizza => pizza.id === item.second_pizza_id);
        if (!pizza || (item.second_pizza_id && !secondPizza)) return null;
        return {
          ...item, pizza, secondPizza,
          name: secondPizza ? 'Две половинки' : pizza.name,
          unitPrice: pizzaPrice(pizza, item.size, secondPizza),
        };
      }).filter(Boolean);
    },
    cartCount() { return this.cart.reduce((sum,item) => sum + item.quantity, 0); },
    total() { return this.cartRows.reduce((sum,item) => sum + item.unitPrice * item.quantity, 0); },
  },
  // deep позволяет сохранить корзину и при изменении количества внутри позиции.
  watch: { cart: { deep: true, handler(value) { saveLocal('crosta-cart', value); } } },
  mounted() { this.loadCatalog(); },
  beforeUnmount() { clearTimeout(this.toastTimer); },
  methods: {
    money, cartKey,
    notify(message) { this.toast = message; clearTimeout(this.toastTimer); this.toastTimer = setTimeout(() => { this.toast = ''; }, 3200); },
    async loadCatalog() {
      this.menuError = '';
      this.loading = true;
      try {
        this.catalog = await api('/pizzas');
        const count = this.cart.length;
        const available = this.catalog.map(pizza => pizza.id);
        this.cart = this.cart.filter(item => available.includes(item.pizza_id)
          && (item.second_pizza_id == null || available.includes(item.second_pizza_id)));
        if (count !== this.cart.length) this.notify('Недоступные позиции убраны из корзины.');
      } catch (error) { this.menuError = error.message; }
      finally { this.loading = false; }
    },
    addToCart(pizza, size, secondPizza = null) {
      if (this.submitting) return this.notify('Дождись сохранения заказа.');
      const line = { pizza_id: pizza.id, size, quantity: 1 };
      if (secondPizza) {
        // Порядок половинок не влияет на позицию в корзине.
        line.pizza_id = Math.min(pizza.id, secondPizza.id);
        line.second_pizza_id = Math.max(pizza.id, secondPizza.id);
      }
      const existing = this.cart.find(item => cartKey(item) === cartKey(line));
      if (this.cartCount >= 50 || (existing && existing.quantity >= 20) || (!existing && this.cart.length >= 20)) return this.notify('Лимит: 20 позиций, 20 пицц одного размера и 50 пицц в заказе.');
      if (existing) existing.quantity++;
      else this.cart.push(line);
      const name = secondPizza ? 'Две половинки' : pizza.name;
      this.notify(`${name}, ${size} см — в корзине`);
    },
    changeQuantity(row, amount) {
      if (this.submitting) return;
      const item = this.cart.find(item => cartKey(item) === cartKey(row));
      if (amount > 0 && (item.quantity >= 20 || this.cartCount >= 50)) return this.notify('Достигнут лимит количества.');
      item.quantity += amount;
      this.cart = this.cart.filter(item => item.quantity > 0);
      if (!this.cart.length) this.$nextTick(() => this.$refs.cart.$el.querySelector('.icon-button').focus());
    },
    openCheckout() { this.orderError = ''; this.$refs.cart.close(); this.$refs.checkout.open(); },
    // Отправляем один заказ за раз. Номер и итог берём из ответа API.
    async submitOrder() {
      if (this.submitting || !this.cart.length) return;
      this.submitting = true; this.orderError = '';
      const body = {customer_name:this.customer.name,phone:this.customer.phone,order_type:this.customer.type,
        address:this.customer.type === 'delivery' ? this.customer.address : '',comment:this.customer.comment,
        items:this.cart.map(item => ({...item}))};
      try {
        const order = await api('/orders','POST',body);
        this.order = order; this.orderNumber = order.id; this.orderCreated = true; this.trackError = '';
        saveLocal('crosta-last-order',order.id);
        this.cart = [];
        this.customer = {name:'',phone:'',type:'pickup',address:'',comment:''};
        this.$refs.checkout.close(); this.$refs.tracking.open();
      } catch (error) { this.orderError = error.message; }
      finally { this.submitting = false; }
    },
    openTracking() { this.$refs.tracking.open(); if (this.orderNumber) this.loadOrder(); },
    // Покупатель запрашивает актуальный статус по номеру заказа.
    async loadOrder() {
      if (!this.orderNumber || this.trackingLoading) return;
      this.trackingLoading = true; this.trackError = ''; this.orderCreated = false;
      try { this.order = await api('/orders/' + this.orderNumber); }
      catch (error) { this.order = null; this.trackError = error.message; }
      finally { this.trackingLoading = false; }
    },
  },
};
</script>
