<template>
  <div class="admin-shell">
    <header class="header wrap"><a class="brand" href="/">crosta<span>.</span></a><nav><a href="/">← Витрина</a><a href="/docs" target="_blank" rel="noreferrer">Swagger ↗</a></nav></header>
    <main class="wrap">
      <div class="admin-title"><div><h1>Управление пиццерией</h1><p>Меню, заказы и статусы приготовления.</p></div><button class="button green" :disabled="loading" @click="refresh">Обновить ↻</button></div>
      <p class="admin-note">Локальная учебная панель. Авторизация не подключена. Используй тестовые контакты.</p>
      <div class="admin-tabs" role="group" aria-label="Разделы управления"><button :class="{active: tab === 'orders'}" :aria-pressed="tab === 'orders'" :disabled="loading || saving" @click="changeTab('orders')">Заказы</button><button :class="{active: tab === 'menu'}" :aria-pressed="tab === 'menu'" :disabled="loading || saving" @click="changeTab('menu')">Меню</button></div>
      <p v-if="error" class="form-error" role="alert">{{ error }}</p>

      <section v-if="tab === 'orders'">
        <div class="admin-toolbar"><h2>Заказы</h2><label>Статус <select v-model="statusFilter" :disabled="loading || saving" @change="loadOrders()"><option value="">Все</option><option v-for="(label,value) in labels" :key="value" :value="value">{{ label }}</option></select></label></div>
        <p v-if="!orders.length && !loading && !error" class="admin-empty">Заказов пока нет. Создай первый на витрине.</p>
        <div class="admin-list">
          <article v-for="order in orders" :key="order.id" class="admin-order">
            <div class="admin-order-head"><h3>№ {{ String(order.id).padStart(4,'0') }}</h3><span class="status" :class="'status-' + order.status">{{ labels[order.status] }}</span><time>{{ formatDate(order.created_at) }}</time></div>
            <div class="admin-order-content"><div><p><b>{{ order.customer_name }}</b> · {{ order.phone }}</p><p>{{ order.order_type === 'pickup' ? 'Самовывоз' : 'Доставка: ' + order.address }}</p><p v-if="order.comment" class="muted">Комментарий: {{ order.comment }}</p></div><ul><li v-for="(item,index) in order.items" :key="index"><span>{{ item.name }} · {{ item.size }} см × {{ item.quantity }}</span><b>{{ money(item.unit_price * item.quantity) }}</b></li></ul></div>
            <div class="admin-order-bottom"><strong>{{ money(order.total) }}</strong><div class="admin-actions"><button v-if="['new','cooking'].includes(order.status)" class="small-button danger" :disabled="saving" @click="askCancel(order)">Отменить</button><button v-if="nextStatus[order.status]" class="button green" :disabled="saving" @click="setStatus(order,nextStatus[order.status])">{{ nextLabels[order.status] }}</button></div></div>
          </article>
        </div>
        <button v-if="hasMore" class="button dark more-button" :disabled="loading" @click="loadOrders(true)">Загрузить ещё ↓</button>
      </section>

      <section v-else>
        <div class="admin-toolbar"><h2>Меню</h2><button class="button green" @click="editPizza()">Добавить пиццу +</button></div>
        <div class="admin-list">
          <article v-for="pizza in pizzas" :key="pizza.id" class="admin-pizza" :class="{inactive: !pizza.active}">
            <img :src="'/img/' + pizza.image" alt="" width="75" height="75">
            <div class="admin-pizza-info">
              <h3>{{ pizza.name }}</h3>
              <p>{{ pizza.category === 'meat' ? 'Мясная' : 'Без мяса' }} · {{ pizza.active ? 'В меню' : 'Скрыта' }}</p>
              <p>25 см — {{ money(pizza.price) }} · 30 см — {{ money(pizza.price_30) }} · 35 см — {{ money(pizza.price_35) }}</p>
            </div>
            <div class="admin-actions">
              <button class="small-button" @click="editPizza(pizza)">Изменить</button>
              <button class="small-button" :class="{danger:pizza.active}" :disabled="saving" @click="togglePizza(pizza)">{{ pizza.active ? 'Убрать из меню' : 'Вернуть в меню' }}</button>
            </div>
          </article>
        </div>
      </section>
    </main>

    <AppDialog ref="editor" :title="editingId ? 'Редактировать пиццу' : 'Новая пицца'">
      <form @submit.prevent="savePizza">
        <label>Название<input v-model.trim="form.name" minlength="2" maxlength="80" required></label><label>Описание<textarea v-model.trim="form.description" rows="3" minlength="5" maxlength="500" required></textarea></label>
        <div class="form-row price-fields">
          <label>Цена за 25 см, ₽<input v-model.number="form.price" type="number" min="1" max="10000" required></label>
          <label>Цена за 30 см, ₽<input v-model.number="form.price_30" type="number" min="1" max="10300" required></label>
          <label>Цена за 35 см, ₽<input v-model.number="form.price_35" type="number" min="1" max="10300" required></label>
        </div>
        <label>Категория<select v-model="form.category"><option value="meat">Мясная</option><option value="vegetarian">Без мяса</option></select></label>
        <label>Изображение<select v-model="form.image"><option v-for="image in images" :key="image.value" :value="image.value">{{ image.label }}</option></select></label><img class="image-preview" :src="'/img/' + form.image" alt="Предпросмотр пиццы" width="100" height="100">
        <div class="form-row"><label class="checkbox-label"><input v-model="form.spicy" type="checkbox">Острая пицца</label><label class="checkbox-label"><input v-model="form.active" type="checkbox">Показывать в меню</label></div>
        <p v-if="formError" class="form-error" role="alert">{{ formError }}</p><button class="button green full" :disabled="saving">{{ saving ? 'Сохраняем…' : 'Сохранить пиццу →' }}</button>
      </form>
    </AppDialog>
    <div class="toast" :class="{visible:toast}" role="status">{{ toast }}</div>
  </div>
</template>

<script>
import AppDialog from './AppDialog.vue';
import { api, money, STATUS_LABELS } from '../api';

function emptyPizza() {
  return {name:'',description:'',price:499,price_30:649,price_35:799,category:'meat',image:'pepperoni.jpg',spicy:false,active:true};
}

export default {
  components: { AppDialog },
  data() {
    return {
      tab:'orders', labels:STATUS_LABELS, orders:[], pizzas:[], statusFilter:'', loading:false,
      hasMore:false, saving:false, error:'', editingId:null, form:emptyPizza(), formError:'',
      nextStatus:{new:'cooking',cooking:'ready',ready:'completed'},
      nextLabels:{new:'Начать готовить →',cooking:'Готов к выдаче →',ready:'Завершить заказ ✓'},
      images:[{value:'pepperoni.jpg',label:'Пепперони'},{value:'margherita.jpg',label:'Маргарита'},{value:'four-cheese.jpg',label:'Четыре сыра'},{value:'bbq.jpg',label:'Цыплёнок BBQ'},{value:'mushroom.jpg',label:'Грибная'},{value:'veggie.jpg',label:'Овощная'}],
      toast:'',toastTimer:null,
    };
  },
  mounted() { this.loadOrders(); },
  beforeUnmount() { clearTimeout(this.toastTimer); },
  methods: {
    money,
    formatDate(value) { return new Date(value + (/[Z+]/.test(value) ? '' : 'Z')).toLocaleString('ru-RU'); },
    notify(message) { this.toast = message; clearTimeout(this.toastTimer); this.toastTimer = setTimeout(() => {this.toast = '';},3200); },
    changeTab(tab) { this.tab = tab; this.refresh(); },
    refresh() { if (this.tab === 'orders') this.loadOrders(); else this.loadMenu(); },
    // При догрузке пропускаем уже показанные заказы. При обновлении читаем с начала.
    async loadOrders(append = false) {
      if (this.loading) return;
      this.loading = true; this.error = '';
      const offset = append ? this.orders.length : 0;
      const params = new URLSearchParams({ limit: 20, offset });
      if (this.statusFilter) params.set('status',this.statusFilter);
      try {
        const orders = await api('/orders?' + params);
        this.orders = append ? this.orders.concat(orders) : orders;
        this.hasMore = orders.length === 20;
      } catch (error) { this.error = error.message; }
      finally { this.loading = false; }
    },
    async loadMenu() {
      this.error = ''; this.loading = true;
      try { this.pizzas = await api('/pizzas?include_hidden=true'); }
      catch (error) { this.error = error.message; }
      finally { this.loading = false; }
    },
    // PATCH меняет только статус. Допустимость перехода проверяет сервер.
    async setStatus(order,status) {
      if (this.saving) return;
      this.saving = true; this.error = '';
      try { await api(`/orders/${order.id}/status`,'PATCH',{status}); await this.loadOrders(); this.notify('Статус обновлён'); }
      catch (error) { this.error = error.message; }
      finally { this.saving = false; }
    },
    askCancel(order) {
      if (window.confirm(`Отменить заказ № ${order.id}?`)) this.setStatus(order, 'cancelled');
    },
    // Копируем поля в форму, чтобы список меню менялся только после сохранения.
    editPizza(pizza = null) {
      this.editingId = pizza ? pizza.id : null;
      if (pizza) { const {id,...fields} = pizza; this.form = {...fields}; }
      else this.form = emptyPizza();
      this.formError = ''; this.$refs.editor.open();
    },
    // ID пиццы определяет, создаём мы новую запись или обновляем существующую.
    async savePizza() {
      if (this.saving) return;
      this.saving = true; this.formError = '';
      try {
        await api(this.editingId ? '/pizzas/' + this.editingId : '/pizzas',this.editingId ? 'PUT' : 'POST',this.form);
        this.$refs.editor.close(); await this.loadMenu(); this.notify('Меню обновлено');
      } catch (error) { this.formError = error.message; }
      finally { this.saving = false; }
    },
    async togglePizza(pizza) {
      if (this.saving) return;
      if (pizza.active && !window.confirm(`Убрать «${pizza.name}» из меню?`)) return;
      this.saving = true;
      this.error = '';
      try {
        if (pizza.active) await api('/pizzas/' + pizza.id,'DELETE');
        else { const {id,...fields} = pizza; await api('/pizzas/' + id,'PUT',{...fields,active:true}); }
        await this.loadMenu(); this.notify(pizza.active ? 'Пицца убрана из меню' : 'Пицца возвращена в меню');
      } catch (error) { this.error = error.message; }
      finally { this.saving = false; }
    },
  },
};
</script>
