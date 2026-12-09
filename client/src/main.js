import { createApp } from 'vue';
import Storefront from './components/Storefront.vue';
import Admin from './components/Admin.vue';
import './style.css';

// Две страницы и два компонента. Для такого проекта Vue Router не нужен.
createApp(location.pathname.endsWith('/admin.html') ? Admin : Storefront).mount('#app');
