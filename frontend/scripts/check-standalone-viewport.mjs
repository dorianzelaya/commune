import assert from 'node:assert/strict'
import { retainedShellHeight } from '../src/utils/standaloneViewport.js'
const checks = [
  [
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784
    },
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 658,
      "editing": false
    },
    784
  ],
  [
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784
    },
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784,
      "editing": false
    },
    784
  ],
  [
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784
    },
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 450,
      "editing": true
    },
    null
  ],
  [
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784
    },
    {
      "screenKey": "844x390",
      "width": 844,
      "height": 330,
      "editing": false
    },
    null
  ],
  [
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 784
    },
    {
      "screenKey": "390x844",
      "width": 320,
      "height": 650,
      "editing": false
    },
    null
  ],
  [
    null,
    {
      "screenKey": "390x844",
      "width": 390,
      "height": 658,
      "editing": false
    },
    null
  ]
]
for (const [saved,current,expected] of checks) assert.equal(retainedShellHeight(saved,current),expected)
console.log('Standalone viewport checks passed')
