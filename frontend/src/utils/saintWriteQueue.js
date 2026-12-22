// Keep a submitted change alive across route unmounts. Serialize writes
// per session and make subsequent reads wait for the confirmed result.
export function createSaintWriteQueue() {
  const tails=new Map()
  function enqueue(key,work) {
    const previous=tails.get(key)
    const result=previous?previous.then(work):Promise.resolve().then(work)
    const tail=result.then(()=>{},()=>{})
    tails.set(key,tail)
    void tail.then(()=>{if(tails.get(key)===tail) tails.delete(key)})
    return result
  }
  async function settled(key) {
    while(tails.has(key)) {
      const tail=tails.get(key)
      await tail
      if(tails.get(key)===tail) tails.delete(key)
    }
  }
  return {enqueue,settled,pending:key=>tails.has(key)}
}
