// 전국 도로 CCTV 목록을 대신 받아 주는 서버(서울 icn1).
// 교통센터 키는 Vercel 환경변수 ITS_KEY에만 있고 응답·기록에 남기지 않는다.
// 응답을 10분 동안 모두가 함께 쓰므로, 쓰는 사람이 늘어도 교통센터 조회는 늘지 않는다.
const API = 'https://openapi.its.go.kr:9443/cctvInfo';
const HOST = 'https://cctvsec.ktict.co.kr/';      // 이 주소의 영상만 싣는다

async function ask(key, type, area) {
  const q = new URLSearchParams({ apiKey: key, type, cctvType: 4, getType: 'json', ...area });
  const r = await fetch(`${API}?${q}`, { signal: AbortSignal.timeout(20000) });
  if (!r.ok) throw Error(`교통센터 응답 ${r.status}`);
  return await r.text();
}

module.exports = async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Cache-Control', 'no-store');
  // 뒤에 아무 글자나 붙여 10분 보관을 피해 가는 요청은 교통센터까지 보내지 않는다
  if (req.method !== 'GET' || (req.url || '').includes('?')) return res.status(400).json({ error: '잘못된 요청' });
  const key = (process.env.ITS_KEY || '').trim();
  try {
    if (!key) {                                    // 키를 넣기 전: 공개 체험용 키로 연결만 확인
      const t = await ask('test', 'ex', { minX: 126.8, maxX: 127.3, minY: 37.3, maxY: 37.7 });
      return res.status(503).json({ error: '키가 아직 없음', link: `교통센터 연결됨 ${t.length}` });
    }
    const korea = { minX: 124.5, maxX: 131.9, minY: 33, maxY: 38.7 };
    const got = await Promise.all(['ex', 'its'].map(async k => {
      const d = JSON.parse(await ask(key, k, korea)).response?.data || [];
      return (Array.isArray(d) ? d : [d]).map(r => [k, +r.coordx, +r.coordy, String(r.cctvname || ''), String(r.cctvurl || '').replace('http://', 'https://')]);
    }));
    const c = got.flat().filter(r => isFinite(r[1]) && isFinite(r[2]) && r[4].startsWith(HOST)).map(r => [r[0], r[1], r[2], r[3], r[4].slice(HOST.length)]);
    if (c.length < 3000) throw Error(`목록이 너무 적음 ${c.length}`);
    res.setHeader('Cache-Control', 'public, max-age=60, s-maxage=600');
    return res.status(200).json({ t: Math.floor(Date.now() / 1000), c });
  } catch (e) {                                    // 오류 글에 주소(키)가 섞이지 않게 정해 둔 말만 내보낸다
    const m = String(e?.message || ''), safe = /^(교통센터 응답 \d+|목록이 너무 적음 \d+)$/.test(m) ? m : `연결 실패 ${e?.name || ''} ${e?.cause?.code || ''}`.trim();
    return res.status(502).json({ error: safe });
  }
};
