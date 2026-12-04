// Copying and sharing a piece of text.
//
// Extracted from the Bible reader so the Seek topic pages share one
// implementation rather than carrying their own copy of the fallback
// chain. The fallbacks are the whole point of this file: Safari refuses
// the async clipboard outside a user-gesture chain, older WebViews have
// no clipboard at all, and navigator.share is absent on desktop.

export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    const ta = document.createElement('textarea')
    ta.value = text
    ta.setAttribute('readonly', '')
    ta.style.position = 'fixed'
    ta.style.opacity = '0'
    document.body.appendChild(ta)
    ta.select()
    let ok = false
    try { ok = document.execCommand('copy') } catch { /* nothing else to try */ }
    document.body.removeChild(ta)
    return ok
  }
}

/**
 * Hands the text to the system share sheet, falling back to the
 * clipboard where there is none. Returns 'shared' or 'copied' so the
 * caller knows which confirmation to show.
 */
export async function shareText(text) {
  if (navigator.share) {
    try {
      await navigator.share({ text })
      return 'shared'
    } catch {
      // Cancelled or unsupported: fall through to the clipboard.
    }
  }
  await copyText(text)
  return 'copied'
}
