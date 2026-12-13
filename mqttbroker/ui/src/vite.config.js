export default {
  base: './',
  build: {
    rollupOptions: {
      output: {
        entryFileNames: 'mqtt-dashboard.js',
        chunkFileNames: 'mqtt-dashboard-[name].js',
        assetFileNames: 'mqtt-dashboard.[ext]'
      }
    }
  }
}
