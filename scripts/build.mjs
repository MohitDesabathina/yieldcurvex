import {build} from 'esbuild'
await build({entryPoints:['ui/main.jsx'],bundle:true,minify:true,outfile:'.runtime/app.js',legalComments:'inline'})
