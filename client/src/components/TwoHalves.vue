<template>
  <article class="pizza-card two-halves">
    <PizzaHalvesImage :left="left.image" :right="right.image" />
    <div class="pizza-heading"><h3>Две половинки</h3></div>
    <p class="pizza-description">Два вкуса в одной пицце. Цена зависит от выбранных половинок.</p>
    <div class="half-options">
      <label>Первая половинка
        <select v-model="leftId">
          <option v-for="pizza in pizzas" :key="pizza.id" :value="pizza.id" :disabled="pizza.id === right.id">{{ pizza.name }}</option>
        </select>
      </label>
      <label>Вторая половинка
        <select v-model="rightId">
          <option v-for="pizza in pizzas" :key="pizza.id" :value="pizza.id" :disabled="pizza.id === left.id">{{ pizza.name }}</option>
        </select>
      </label>
    </div>
    <div class="sizes" role="group" aria-label="Размер: Две половинки">
      <button v-for="value in [25, 30, 35]" :key="value" :class="{selected: size === value}" :aria-pressed="size === value" @click="size = value">{{ value }} см</button>
    </div>
    <div class="pizza-bottom">
      <strong aria-live="polite">{{ money(price) }}</strong>
      <button class="add-button" aria-label="Добавить: Две половинки" @click="$emit('add', left, size, right)">В корзину <span>+</span></button>
    </div>
  </article>
</template>

<script>
import { money, pizzaPrice } from '../api';
import PizzaHalvesImage from './PizzaHalvesImage.vue';

export default {
  components: { PizzaHalvesImage },
  props: { pizzas: { type: Array, required: true } },
  emits: ['add'],
  data() {
    return { leftId: this.pizzas[0].id, rightId: this.pizzas[1].id, size: 30 };
  },
  computed: {
    left() { return this.pizzas.find(pizza => pizza.id === this.leftId) || this.pizzas[0]; },
    // Если выбранный правый вкус недоступен, берём другой вкус из меню.
    right() {
      return this.pizzas.find(pizza => pizza.id === this.rightId && pizza.id !== this.left.id)
        || this.pizzas.find(pizza => pizza.id !== this.left.id);
    },
    price() { return pizzaPrice(this.left, this.size, this.right); },
  },
  watch: {
    pizzas() {
      this.rightId = this.right.id;
      this.leftId = this.left.id;
    },
  },
  methods: { money },
};
</script>
