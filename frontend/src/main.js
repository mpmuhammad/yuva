import { createApp } from 'vue'
import { FrappeUI, frappeRequest, setConfig } from 'frappe-ui'
import App from './App.vue'
import router from './router'
import './style.css'

setConfig('resourceFetcher', frappeRequest)
createApp(App).use(router).use(FrappeUI, { socketio: false }).mount('#app')
