const paths = {
  book: 'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
  plug: 'M8 3v5m8-5v5M5 8h14v3a7 7 0 0 1-14 0ZM12 18v4',
  moon: 'M20.9 13A9 9 0 1 1 11 3a7 7 0 0 0 9.9 10Z',
  sun: 'M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  flat: 'M3 21V10l9-7 9 7v11ZM3 10h18M12 3v18',
  cube: 'm12 2 9 5v10l-9 5-9-5V7ZM3 7l9 5 9-5M12 12v10',
  reset: 'M3 5v6h6M3.3 11a9 9 0 1 1 2.2 7',
  expand: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  plus: 'M5 12h14M12 5v14',
  minus: 'M5 12h14',
  close: 'M5 5l14 14m0-14L5 19',
  orbit: 'M19 8C10-1-2 17 7 19S28 9 19 8ZM7 9C-2 6 3 19 15 18m4-1q6-3 1-7M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z',
  layers: 'm12 3 10 5-10 5L2 8ZM2 12l10 5 10-5M2 16l10 5 10-5',
  chev: 'm5 9 7 7 7-7',
  radio: 'M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0ZM7 7q-5 5 0 10M17 7q5 5 0 10M4 4q-7 8 0 16M20 4q7 8 0 16',
  spark: 'M10 3q0 9 8 9-8 0-8 9 0-9-8-9 8 0 8-9ZM19 2v6m-3-3h6M20 16v5m-2.5-2.5h5',
  activity: 'M2 12h5l3-9 4 18 3-9h5',
  thermometer: 'M9 14V5a3 3 0 1 1 6 0v9a5 5 0 1 1-6 0ZM12 9v9m6-12h2m-2 4h1',
  drop: 'M12 2S4.5 11 4.5 14.5a7.5 7.5 0 0 0 15 0C19.5 11 12 2 12 2ZM8 15q0 2 2.5 3',
  leaf: 'M3 20h18M12 19v-5q0-11 10-10 0 9-10 10M12 17Q2 17 2 8q9 0 10 9Z',
  send: 'M21 3 3 10l8 3 3 8ZM11 13 21 3',
  shade: 'M3 4h18v3H3Zm2 3v11h14V7M5 11h14M5 15h14M12 18v3',
  vent: 'M2 13l10-7 10 7M5 12v8h14v-8M12 6l9-3M9 20v-5h6v5',
  cloud: 'M6 18a4.5 4.5 0 0 1-.2-9A6.5 6.5 0 0 1 18 10a4 4 0 0 1 0 8Z',
  lamp: 'M3 6h18v4H3zM6 13l-2 4M12 13v6M18 13l2 4',
  heat: 'M6 21C10 14 2 10 6 3M12 21C16 14 8 10 12 3M18 21C22 14 14 10 18 3',
  tap: 'M3 4h14v5M3 2v5m11 2h6m-3 3s-3 4-3 6a3 3 0 0 0 6 0q0-2-3-6Z'
}

export function paintIcons() {
  for (const element of document.querySelectorAll('i[data-icon]')) {
    element.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[element.dataset.icon]}"/></svg>`
  }
}
