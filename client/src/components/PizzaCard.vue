<template>
  <article class="pizza-card" :data-id="pizza.id">
    <div class="pizza-image">
      <img :src="'/img/' + pizza.image" :alt="pizza.name" width="400" height="400" loading="lazy">
      <span v-if="pizza.spicy" class="pizza-tag spicy-tag">Острая</span>
    </div>
    <div class="pizza-heading"><h3>{{ pizza.name }}</h3><span v-if="pizza.category === 'vegetarian'" class="vegetarian-mark" aria-label="Без мяса">Без мяса</span></div>
    <p class="pizza-description">{{ pizza.description }}</p>
    <div class="sizes" role="group" :aria-label="'Размер: ' + pizza.name">
      <button v-for="value in [25, 30, 35]" :key="value" :class="{selected: size === value}" :aria-pressed="size === value" @click="size = value">{{ value }} см</button>
    </div>
    <div class="pizza-bottom"><strong>{{ money(price) }}</strong><button class="add-button" :aria-label="'Добавить: ' + pizza.name" @click="$emit('add', pizza, size)">Выбрать <span>+</span></button></div>
  </article>
</template>

<script>
import { money, pizzaPrice } from '../api';

export default {
  props: { pizza: { type: Object, required: true } },
  emits: ['add'],
  data() { return { size: 30 }; },
  computed: { price() { return pizzaPrice(this.pizza, this.size); } },
  methods: { money },
};
</script>
