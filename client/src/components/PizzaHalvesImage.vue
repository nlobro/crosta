<template>
  <div class="split-image" aria-hidden="true">
    <div v-for="(image, index) in [left, right]" :key="index" class="split-half">
      <img :src="'/img/' + image" :data-image="image" alt="" width="400" height="400" loading="lazy">
    </div>
  </div>
</template>

<script>
export default {
  props: {
    left: { type: String, required: true },
    right: { type: String, required: true },
  },
};
</script>
