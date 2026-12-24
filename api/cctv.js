// 전국 도로 CCTV 목록을 나눠 주는 서버(서울 icn1).
// 교통센터가 클라우드 서버 접속을 막아서, 이수정 님 PC가 data 가지에 올려 둔 목록을 읽는다. 여기에는 키가 없다.
const LIST = 'https://raw.githubusercontent.com/leesujung81-netizen/cctv-map/data/cctv.json';

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Cache-Control', 'no-store');
  // 뒤에 아무 글자나 붙여 5분 보관을 피해 가는 요청은 받지 않는다
  if (req.method !== 'GET' || (req.url || '').includes('?')) return res.status(400).json({ error: '잘못된 요청' });
  try {
    const r = await fetch(LIST, { signal: AbortSignal.timeout(15000) });
    if (!r.ok) throw Error();
    const text = await r.text();
    if (!text.startsWith('{"t":')) throw Error();
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    res.setHeader('Cache-Control', 'public, max-age=60, s-maxage=300');
    return res.status(200).send(text);
  } catch (e) {
    return res.status(502).json({ error: '목록을 못 읽음' });
  }
};
