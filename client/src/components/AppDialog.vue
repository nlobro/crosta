<template>
  <dialog ref="dialog" :class="drawer ? 'drawer' : 'modal'" :aria-label="title">
    <div class="dialog-top">
      <h2>{{ title }}</h2>
      <button type="button" class="icon-button" :aria-label="'Закрыть: ' + title" @click="close">×</button>
    </div>
    <slot />
  </dialog>
</template>

<script>
export default {
  props: { title: { type: String, required: true }, drawer: Boolean },
  methods: {
    open() { this.$refs.dialog.showModal(); },
    close() { this.$refs.dialog.close(); },
  },
};
</script>
