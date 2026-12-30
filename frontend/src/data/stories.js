/**
 * 故事记词 · 本地内容数据
 *
 * 每则故事把 6–8 个真实的 CET 四六级词汇织进一段短情节，并给每个词配一条
 * 「词根」或「联想」提示。故事是记忆的脚手架，不是词典例句；词根拆解尽量
 * 采用常见构词法，谐音联想只是拐杖，标注为「联想」以示区别。
 * 音标为美式音标（与线上词库一致），打开故事时仍会用线上词库补全 ID 与发音。
 */
export const stories = [
  {
    id: 'rainy-study-room',
    no: '01',
    title: '雨夜自习室',
    subtitle: '坚持，是把词放进画面里',
    level: 'cet4',
    levelLabel: 'CET-4',
    minutes: 2,
    text: `窗外的雨越下越大，自习室里只剩最后一盏灯。林夏盯着满页的单词，第一次想 abandon——把书一合，回宿舍算了。可她抬头看见桌角那张写满目标的便签，又停下来 consider：自己当初为什么出发？她深吸一口气，决定继续 pursue 那个看起来很远的目标。
她把每个词都放进一幅 vivid 的画面里：雨滴、灯光、走廊尽头的猫。画面越清楚，她越能 capture 住词义，而不是死记字母。合上书时，她忽然觉得，明天那场考试并没有那么可怕——她已经找到了 approach 它的方法。`,
    words: [
      {
        word: 'abandon', pos: 'v.', meaning: '放弃；抛弃', phonetic: "[ə'bændən]", method: '联想',
        tip: '拆成 a-ban-don，谐音「一把搬不动」——东西太重搬不动，索性放弃。',
      },
      {
        word: 'consider', pos: 'v.', meaning: '考虑；认为', phonetic: "[kən'sɪdər]", method: '词根',
        tip: 'con（一起）+ sider（星星）→ 一起看星星、慢慢思量，就是「考虑」。',
      },
      {
        word: 'pursue', pos: 'v.', meaning: '追求；追赶', phonetic: "[pər'suː]", method: '词根',
        tip: 'pur（向前）+ sue（跟随）→ 向前跟着不放，追求、追赶。',
      },
      {
        word: 'vivid', pos: 'adj.', meaning: '生动的；鲜明的', phonetic: "['vɪvɪd]", method: '词根',
        tip: 'viv（生命、活）+ id → 像活的一样有画面感，生动的。',
      },
      {
        word: 'capture', pos: 'v.', meaning: '捕捉；抓取；记录下', phonetic: "['kæptʃər]", method: '词根',
        tip: 'capt（抓）+ ure → 一把抓住，捕捉；把画面「抓」下来就是记录。',
      },
      {
        word: 'approach', pos: 'v. / n.', meaning: '接近；方法', phonetic: "[ə'proʊtʃ]", method: '词根',
        tip: 'ap（朝向）+ proach（靠近）→ 向目标走近，接近；走近问题的路，就是方法。',
      },
    ],
  },
  {
    id: 'mountain-train',
    no: '02',
    title: '穿山列车',
    subtitle: '把远方变成一间亮灯的小屋',
    level: 'cet4',
    levelLabel: 'CET-4',
    minutes: 2,
    text: `那趟慢车要开六个小时，终点是一个 remote 的山谷小镇。列车钻进长长的 tunnel，黑暗里只剩铁轨的回声。阿远此行的目的很简单：explore 一条地图上没有标出的溪谷。
下车后，他意外 discover 了一间废弃的候车室。村民们起初有些 resistance——他们不明白这个外来人想做什么。阿远没有争辩，只是花了两个周末，把旧车厢 convert 成一间小小的阅览室。灯亮起来的那晚，质疑声渐渐变成了道谢。`,
    words: [
      {
        word: 'remote', pos: 'adj.', meaning: '遥远的；偏僻的', phonetic: "[rɪ'moʊt]", method: '词根',
        tip: 're（向后）+ mote（移动）→ 被移到很远的地方，遥远的、偏僻的。',
      },
      {
        word: 'tunnel', pos: 'n.', meaning: '隧道', phonetic: "['tʌnl]", method: '联想',
        tip: '中间双写 n，像两道拱门；谐音「通你」——打通山体的通道，隧道。',
      },
      {
        word: 'explore', pos: 'v.', meaning: '探索；探险', phonetic: "[ɪk'splɔːr]", method: '词根',
        tip: 'ex（向外）+ plore（呼喊、搜寻）→ 走出去寻找，探索、探险。',
      },
      {
        word: 'discover', pos: 'v.', meaning: '发现', phonetic: "[dɪ'skʌvər]", method: '词根',
        tip: 'dis（去掉）+ cover（盖子）→ 揭开盖子，发现。',
      },
      {
        word: 'convert', pos: 'v.', meaning: '转变；改造', phonetic: "[kən'vɜːrt]", method: '词根',
        tip: 'con（完全）+ vert（转）→ 完全转过来，转变；把旧车厢转成阅览室就是改造。',
      },
      {
        word: 'resistance', pos: 'n.', meaning: '抵抗；阻力', phonetic: "[rɪ'zɪstəns]", method: '词根',
        tip: 're（反）+ sist（站）+ ance → 反着站、不肯让路，抵抗、阻力。',
      },
    ],
  },
  {
    id: 'breakfast-alley',
    no: '03',
    title: '巷口的早餐铺',
    subtitle: '烟火气，是每天早起的理由',
    level: 'cet4',
    levelLabel: 'CET-4',
    minutes: 2,
    text: `老城区的 resident 大多互相认识。清晨五点，巷口那家早餐铺先亮起灯，nearby 的几栋楼便跟着醒了。街面渐渐 noisy 起来：油锅、车铃、招呼声。住在三楼的老周穿过狭长的 corridor，扶着栏杆慢慢下楼，买一份吃了二十年的豆浆油条。
这是他的 daily 仪式，也是他和这条街打招呼的方式。有人问他为什么不去新城住高楼，他笑笑说：这里有烟火气。早起的年轻人背着书包 chase 各自的梦想，老周总要多塞一个茶叶蛋——他觉得，新的一天总该 hopeful 一点。`,
    words: [
      {
        word: 'resident', pos: 'n.', meaning: '居民', phonetic: "['rezɪdənt]", method: '词根',
        tip: 're（回）+ sid（坐）+ ent（人）→ 回到这里坐下来生活的人，居民。',
      },
      {
        word: 'nearby', pos: 'adj. / adv.', meaning: '附近的；在附近', phonetic: "[ˌnɪr'baɪ]", method: '组合词',
        tip: 'near（近）+ by（旁边）→ 就在旁边的，附近的。',
      },
      {
        word: 'noisy', pos: 'adj.', meaning: '喧闹的；嘈杂的', phonetic: "['nɔɪzi]", method: '词根',
        tip: 'noise（噪音）+ y（形容词后缀）→ 充满噪音的，喧闹的。',
      },
      {
        word: 'corridor', pos: 'n.', meaning: '走廊；过道', phonetic: "['kɔːrɪdɔːr]", method: '联想',
        tip: '读起来像「靠里走」——楼房里面供人通行的长道，走廊。',
      },
      {
        word: 'daily', pos: 'adj. / n.', meaning: '每日的；日报', phonetic: "['deɪli]", method: '词根',
        tip: 'day（天、日）+ ly（每…的）→ 每天的；每天发行的报纸就是日报。',
      },
      {
        word: 'hopeful', pos: 'adj.', meaning: '抱有希望的', phonetic: "['hoʊpfl]", method: '词根',
        tip: 'hope（希望）+ ful（充满…的）→ 心里装满希望的。',
      },
      {
        word: 'chase', pos: 'v. / n.', meaning: '追逐；追求', phonetic: "[tʃeɪs]", method: '联想',
        tip: '读音 /tʃeɪs/ 短促有力，像迈开步子追出去的动作——追逐。',
      },
    ],
  },
  {
    id: 'hilltop-talk',
    no: '04',
    title: '山顶的演讲',
    subtitle: '好的表达，是让别人也想开口',
    level: 'cet4',
    levelLabel: 'CET-4',
    minutes: 3,
    text: `学校要在山顶礼堂办一场分享会，主题是「家乡的变化」。作为发起人，苏禾先上台 emphasize 了一点：这次不是比谁的口才好，而是把真实的故事讲清楚。她 propose 每个人只讲一个变化——从 fundamental 的小事说起：一条路、一盏灯、一间教室。
有人讲家乡如何 industrialize，工厂带来了工作，也带来了新的问题；有人讲自己第一次抓住 opportunity 时的紧张。台下有 challenge，也有笑声。最后，一位平时最害羞的同学走上台，声音很轻，却让全场安静下来。苏禾忽然明白，好的分享不是展示 confidence，而是 inspire 别人也愿意开口。`,
    words: [
      {
        word: 'emphasize', pos: 'v.', meaning: '强调；着重', phonetic: "['emfəsaɪz]", method: '词根',
        tip: 'em（使…突出）+ phase（说、表达）→ 把某一点说得更突出，强调。',
      },
      {
        word: 'propose', pos: 'v.', meaning: '提议；建议', phonetic: "[prə'poʊz]", method: '词根',
        tip: 'pro（向前）+ pose（放）→ 把想法放到大家面前，提议。',
      },
      {
        word: 'fundamental', pos: 'adj.', meaning: '基本的；根本的', phonetic: "[ˌfʌndə'mentl]", method: '词根',
        tip: 'fund（基础、底子）+ amental → 处在最底层的，基本的、根本的。',
      },
      {
        word: 'industrialize', pos: 'v.', meaning: '使工业化', phonetic: "[ɪn'dʌstriəlaɪz]", method: '词根',
        tip: 'industry（工业）+ ial + ize（使…化）→ 使…工业化。',
      },
      {
        word: 'opportunity', pos: 'n.', meaning: '机会；时机', phonetic: "[ˌɑːpər'tuːnəti]", method: '词根',
        tip: 'op（朝向）+ port（港口）→ 船顺着风驶向港口的好时机，机会。',
      },
      {
        word: 'challenge', pos: 'n. / v.', meaning: '挑战；质疑', phonetic: "['tʃælɪndʒ]", method: '联想',
        tip: '想象比赛前对手把手套扔到你面前——这就是 challenge，挑战。',
      },
      {
        word: 'confidence', pos: 'n.', meaning: '信心；自信', phonetic: "['kɑːnfɪdəns]", method: '词根',
        tip: 'con（完全）+ fid（相信）+ ence → 完全相信自己，信心。',
      },
      {
        word: 'inspire', pos: 'v.', meaning: '鼓舞；启发', phonetic: "[ɪn'spaɪər]", method: '词根',
        tip: 'in（进入）+ spire（呼吸）→ 把一口气吹进心里，鼓舞、启发。',
      },
    ],
  },
  {
    id: 'lab-lights',
    no: '05',
    title: '实验室的灯',
    subtitle: '数据不会因为人喜欢就改变',
    level: 'cet6',
    levelLabel: 'CET-6',
    minutes: 3,
    text: `凌晨一点，实验室的灯还亮着。陈默在白板上写下今天的 hypothesis：改变光照时间，也许能让幼苗长得更壮。导师提醒他，想法再漂亮，也要靠 empirical 的证据说话——数据不会因为人喜欢就改变。
他们做了一个 deliberate 的设计：先定对照组，再逐一记录变量。前两周，效果微乎其微，差距几乎可以 diminish 到看不见；有人劝他换课题，他却选择 persist。第三周，记录本上终于出现了稳定的差异。那一刻，他们并没有欢呼，只是 acknowledge：这还只是一个开始。接下来要做的，是 enhance 实验的重复次数，让结论经得起追问。`,
    words: [
      {
        word: 'hypothesis', pos: 'n.', meaning: '假说；假设', phonetic: "[haɪ'pɑːθəsɪs]", method: '词根',
        tip: 'hypo（在下面）+ thesis（放置、论点）→ 放在下面作为出发点的论点，假说。',
      },
      {
        word: 'empirical', pos: 'adj.', meaning: '以实验为依据的；经验主义的', phonetic: "[ɪm'pɪrɪkl]", method: '词根',
        tip: 'em/en（在…之中）+ pir（尝试、实验）→ 从实验里得来的，实证的。',
      },
      {
        word: 'deliberate', pos: 'adj.', meaning: '深思熟虑的；故意的', phonetic: "[dɪ'lɪbərət]", method: '词根',
        tip: 'de + liber（称量）+ ate → 反复掂量过的，深思熟虑的。',
      },
      {
        word: 'diminish', pos: 'v.', meaning: '减少；减弱', phonetic: "[dɪ'mɪnɪʃ]", method: '词根',
        tip: 'di + min（小）+ ish（使…）→ 使变小，减少、减弱。',
      },
      {
        word: 'persist', pos: 'v.', meaning: '坚持；持续', phonetic: "[pər'sɪst]", method: '词根',
        tip: 'per（一直）+ sist（站）→ 一直站在那里不动摇，坚持、持续。',
      },
      {
        word: 'acknowledge', pos: 'v.', meaning: '承认；致谢', phonetic: "[ək'nɑːlɪdʒ]", method: '词根',
        tip: 'ac（加强）+ knowledge（知道）→ 明确表示自己知道，承认；也用于感谢。',
      },
      {
        word: 'enhance', pos: 'v.', meaning: '提高；加强', phonetic: "[ɪn'hæns]", method: '词根',
        tip: 'en（使…）+ hance（高）→ 使更高，提高、加强。',
      },
    ],
  },
  {
    id: 'letter-to-future',
    no: '06',
    title: '给未来的一封信',
    subtitle: '把想成为的样子，先写下来',
    level: 'cet6',
    levelLabel: 'CET-6',
    minutes: 3,
    text: `毕业前，老师让每个人写一封给未来自己的信。周予写下的第一句是：希望你依然 ambitious，但别让熬夜成为你的 notorious 标签——健康不是可以随便透支的东西。
她在信里提醒自己，别把 abbreviation 当成语言的全部：少发缩写、多写完整的句子，才能把话说清楚。她也 advocate 一个小习惯：每周至少读一本与专业无关的书。因为她渐渐发现，那些看似无用的阅读，恰恰是让人保持 versatile 的 indispensable 养分。信的末尾，她写下自己的承诺：无论将来做什么，都要 uphold 诚实与好奇；每天运动半小时，做一个 vigorous 的人。`,
    words: [
      {
        word: 'ambitious', pos: 'adj.', meaning: '有抱负的；有雄心的', phonetic: "[æm'bɪʃəs]", method: '词根',
        tip: 'amb（周围）+ it（走）+ ious → 四处奔走争取的人，有抱负的、有雄心的。',
      },
      {
        word: 'notorious', pos: 'adj.', meaning: '臭名昭著的；出了名的', phonetic: "[noʊ'tɔːriəs]", method: '词根',
        tip: 'not（知道）+ orious → 因不好的事而人人皆知，臭名昭著的。',
      },
      {
        word: 'abbreviation', pos: 'n.', meaning: '缩写；缩略词', phonetic: "[əˌbriːvi'eɪʃn]", method: '词根',
        tip: 'ab（加强）+ brev（短）+ iation → 把词变短的结果，缩写。',
      },
      {
        word: 'advocate', pos: 'v. / n.', meaning: '提倡；拥护者', phonetic: "['ædvəkeɪt]", method: '词根',
        tip: 'ad（朝向）+ voc（声音、喊）+ ate → 朝公众发声，提倡；发声的人就是拥护者。',
      },
      {
        word: 'indispensable', pos: 'adj.', meaning: '不可缺少的；必不可少的', phonetic: "[ˌɪndɪ'spensəbl]", method: '词根',
        tip: 'in（不）+ dispens（分发、免除）+ able → 不能被省掉的，不可缺少的。',
      },
      {
        word: 'versatile', pos: 'adj.', meaning: '多才多艺的；多功能的', phonetic: "['vɜːrsətl]", method: '词根',
        tip: 'vers（转）+ atile（能…的）→ 能朝多个方向转的，多面手的、多功能的。',
      },
      {
        word: 'uphold', pos: 'v.', meaning: '维护；支持；坚持（原则等）', phonetic: "[ʌp'hoʊld]", method: '组合词',
        tip: 'up（向上）+ hold（举着）→ 高高举起来支持，维护、坚持。',
      },
      {
        word: 'vigorous', pos: 'adj.', meaning: '精力充沛的；有力的', phonetic: "['vɪɡərəs]", method: '词根',
        tip: 'vigor（活力）+ ous（充满…的）→ 元气满满的，精力充沛的。',
      },
    ],
  },
]

export function findStory(id) {
  return stories.find((s) => s.id === id) || stories[0]
}
