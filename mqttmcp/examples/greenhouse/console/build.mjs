import fs from 'node:fs'
import path from 'node:path'
import {createRequire} from 'node:module'

const deps = process.env.WORK || process.cwd()
const require = createRequire(path.join(deps,'package.json'))
const esbuild = require('esbuild')
const get = p => fs.readFileSync(p,'utf8')
const font = fs.readFileSync(path.join(deps,'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2')).toString('base64')
const result = await esbuild.build({
  entryPoints:['./live.js'],
  bundle:true, write:false, minify:true, legalComments:'inline', target:'es2022',
  nodePaths:[path.join(deps,'node_modules')]
})
const notices = ['three/LICENSE','mqtt/LICENSE.md','@fontsource-variable/inter/LICENSE']
  .map(file => get(path.join(deps,'node_modules',file))).join('\n')
const page = get('page.html').replace('</head>',() => '<!--\n'+notices+'\n-->\n</head>').replace('/*stylesheet*/', () => get('style.css').replace('FONT_DATA',font))
  .replace('/*app*/', () => result.outputFiles[0].text.replace(/[ \t]+$/gm,'').replaceAll(/<\/script/gi,'<\\/script'))
fs.writeFileSync(process.env.PAGE || '../static/greenhouse/index.html',page)
