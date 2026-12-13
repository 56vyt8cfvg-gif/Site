# -*- coding: utf-8 -*-
"""Une page par publication : actus/<id>/index.html (lien unique a donner a Metricool / aux reseaux).

Usage (depuis la racine du site) :  python3 actus/pages.py
- donne un "id" a chaque publication de actus/posts.json qui n'en a pas (la date, puis date-2, date-3... si plusieurs le meme jour)
- (re)ecrit actus/<id>/index.html pour chaque publication, avec l'apercu (titre, texte, image) pour Facebook et les autres
- l'en-tete et le pied de page sont repris de actus.html : ils restent identiques au reste du site
Ne touche a aucun autre fichier.
"""
import json, os, re, html

SITE = 'https://royaumesdepoche.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS = os.path.join(ROOT, 'actus', 'posts.json')


def absolu(src):
    """chemins relatifs a la racine -> chemins absolus /..., pour que la page marche depuis actus/<id>/"""
    def fix(m):
        attr, q, url = m.group(1), m.group(2), m.group(3)
        if re.match(r'^(https?:|mailto:|#|/|data:)', url):
            return m.group(0)
        return '%s=%s/%s%s' % (attr, q, url, q)
    return re.sub(r'(href|src)=(["\'])([^"\']*)\2', fix, src)


def morceaux():
    a = open(os.path.join(ROOT, 'actus.html'), encoding='utf-8').read()
    tete = a[a.index('<head>') + 6:a.index('</head>')]
    style = re.findall(r'<link rel="stylesheet"[^>]*>|<link rel="icon"[^>]*>|<meta name="theme-color"[^>]*>|<meta name="viewport"[^>]*>|<script>try\{var L=.*?</script>', tete, re.S)
    entete = a[a.index('<header'):a.index('</header>') + 9]
    pied = a[a.index('<footer>'):a.index('</body>')]
    return absolu('\n'.join(style)), absolu(entete), absolu(pied)


def ids(posts):
    pris = {p['id'] for p in posts if p.get('id')}
    for p in sorted(posts, key=lambda p: p['date']):
        if p.get('id'):
            continue
        base = p['date']; i = 1; cand = base
        while cand in pris:
            i += 1; cand = '%s-%d' % (base, i)
        p['id'] = cand; pris.add(cand)


def page(p, style, entete, pied):
    e = lambda s: html.escape(str(s or ''), quote=True)
    meds = p.get('medias') or []
    img = next((m for m in meds if not re.search(r'\.(mp4|mov|webm)$', m, re.I)), None)
    vid = next((m for m in meds if re.search(r'\.(mp4|mov|webm)$', m, re.I)), None)
    url = '%s/actus/%s/' % (SITE, p['id'])
    resume = re.sub(r'\s+', ' ', p.get('texte') or '').strip()
    resume = resume[:197] + '…' if len(resume) > 200 else resume
    og = ['<meta property="og:type" content="article">',
          '<meta property="og:site_name" content="Royaumes de poche">',
          '<meta property="og:url" content="%s">' % url,
          '<meta property="og:title" content="%s">' % e(p.get('titre')),
          '<meta property="og:description" content="%s">' % e(resume),
          '<meta name="twitter:card" content="summary_large_image">']
    if img:
        og.append('<meta property="og:image" content="%s/%s">' % (SITE, e(img)))
    if vid:
        og.append('<meta property="og:video" content="%s/%s">' % (SITE, e(vid)))
    m = ''.join('<video src="/%s" controls playsinline preload="metadata"%s></video>' % (e(s), (' poster="/%s"' % e(img)) if img else '')
                if re.search(r'\.(mp4|mov|webm)$', s, re.I) else '<img src="/%s" alt="" loading="lazy">' % e(s) for s in meds)
    texte = e(p.get('texte')).replace('\n', '<br>')
    return '''<!DOCTYPE html>
<html lang="fr" data-l="fr">
<head>
<meta charset="utf-8">
<title>%(titre)s · Royaumes de poche</title>
<meta name="description" content="%(resume)s">
<link rel="canonical" href="%(url)s">
%(og)s
%(style)s
</head>
<body>
%(entete)s
<main class="doc actus">
<p class="sub"><a href="/actus.html">← Toutes les actus</a></p>
<article class="post" id="%(id)s"><time data-d="%(date)s">%(date)s</time><h2>%(titre)s</h2>%(med)s<p>%(texte)s</p></article>
<p class="cta" style="margin-top:34px"><a class="btn" href="https://apps.apple.com/fr/app/royaumes-de-poche/id6834372925">📲 Télécharger sur l'App Store</a></p>
</main>
<script>(function(){var t=document.querySelector('time[data-d]');try{t.textContent=new Date(t.dataset.d+'T12:00:00').toLocaleDateString(document.documentElement.lang||'fr',{weekday:'long',day:'numeric',month:'long',year:'numeric'})}catch(e){}})()</script>
%(pied)s
</body>
</html>
''' % dict(titre=e(p.get('titre')), resume=e(resume), url=url, og='\n'.join(og), style=style, entete=entete,
           id=e(p['id']), date=e(p['date']), texte=texte, pied=pied,
           med=('<div class="med%s">%s</div>' % (' multi' if len(meds) > 1 else '', m)) if m else '')


def main():
    d = json.load(open(POSTS, encoding='utf-8'))
    posts = d.get('posts', [])
    ids(posts)
    json.dump(d, open(POSTS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    style, entete, pied = morceaux()
    for p in posts:
        dos = os.path.join(ROOT, 'actus', p['id'])
        os.makedirs(dos, exist_ok=True)
        with open(os.path.join(dos, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(page(p, style, entete, pied))
        print('%s/actus/%s/' % (SITE, p['id']))


if __name__ == '__main__':
    main()
