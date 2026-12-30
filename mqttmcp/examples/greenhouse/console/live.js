import './app.js'

if (location.protocol === 'http:' && location.hostname === '127.0.0.1' &&
    location.pathname.startsWith('/clients/greenhouse/')) {
  document.getElementById('endpoint').value = 'ws://' + location.host + '/ws'
  document.getElementById('connectForm').requestSubmit()
}
