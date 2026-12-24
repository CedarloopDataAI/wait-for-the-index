'use strict'
const get = id => document.getElementById(id)
function controls(attr, handler) {
  const all = [...document.querySelectorAll('[data-' + attr + ']')]
  function activate(b) {
    all.forEach(other => other.setAttribute('aria-pressed', String(b === other)))
    handler(b.dataset[attr])
  }
  for (const [i,b] of all.entries()) {
    b.addEventListener('click', () => activate(b))
    b.addEventListener('keydown', event => {
      const j = {ArrowRight:i+1, ArrowLeft:i-1, Home:0, End:all.length-1}[event.key]
      if (j === undefined) return
      event.preventDefault()
      const next = all[(j+all.length)%all.length]
      next.focus()
      activate(next)
    })
  }
}
const frames = [
  ['✓ 5991','No sample','I later verified a ClaimCreated event at this block time. It records the title, proof and onchain ID. The event by itself tells me nothing about visibility on the website.'],
  ['✓ 5991','Absent','The interface showed success by 20:51:20. My next public check found zero entries for my wallet. I kept the transaction under review.'],
  ['✓ 5991','52 · absent','The later event check confirms the claim existed by now. The public list still shows 52 entries. A missing row alone cannot justify a retry.'],
  ['✓ 5991','53 · listed','The response now includes claim 11307. The claimant, title, body and proof URI match. I checked the share link in a signed-out browser.']
]
controls('step', s => {
  const [chain,status,action] = frames[Number(s)]
  get('chain').textContent = chain
  get('listed').textContent = status
  get('listed').classList.toggle('positive',s === '3')
  get('action').textContent = action
})
const choices = {
  empty:'My route. Check sponsor availability for the specific network, then open the embedded wallet. Verify the claim and reject any unexpected payment prompt.',
  native:'The guide describes the direct path. Check the network, funding, contract, amount and bounty ID. My experiment used the browser with a sponsored account.',
  none:'Reading listings, checking the written deadline and planning a proof are still possible. I would defer any submission until I had an authorized way to pay for gas.'
}
controls('wallet',s => get('choice').textContent = choices[s])
const example = get('schema').textContent
controls('mock',s => {
  get('schema').textContent = s === 'ok' ? example.replace('null','11307').replace('indexing','listed').replace('check_receipt','open_proof') : example
  get('advice').textContent = s === 'ok' ? 'Resolve the same receipt to the public proof link.' : 'Keep the transaction reference and wait.'
})
