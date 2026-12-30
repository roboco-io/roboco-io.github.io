from pathlib import Path
import subprocess, tempfile, shutil, os, sys
root=Path(__file__).resolve().parent
base=Path(sys.argv[1]).resolve()
rev="3c8fe1fc16a48a56a87f309a9ef2e86bb3873562"
tmp=tempfile.TemporaryDirectory()
os.chdir(tmp.name)
subprocess.run(["git","-C",str(base),"archive","--format=tar","-o",str(Path.cwd()/"source.tar"),rev,"backend"],check=True)
subprocess.run(["tar","xf","source.tar"],check=True)
shutil.copy(root/"replay_test.go","backend/internal/service/replay_test.go")
s=Path('backend/internal/service/article.go')
r=Path('backend/internal/repository/article.go')
source=s.read_text()
repo=r.read_text()
hook='''if _, err := s.FavoriteArticle(slug, userID); err != nil { return nil, err }
'''
for mode in ['baseline','split','atomic','mutant']:
 a=source
 if mode in ('atomic','mutant'):
  a=a.replace('favorited, err = s.articleRepo.IsFavorited(currentUserID, article.ID)','article.FavoritesCount, favorited, err = s.articleRepo.Snapshot(currentUserID, article.ID)')
  r.write_text(repo+'''
func (r *ArticleRepository) Snapshot(userID, articleID int) (int,bool,error) {
 var n int
 var mine bool
 err:=r.db.QueryRow("SELECT COUNT(*), COUNT(CASE WHEN user_id = ? THEN 1 END) > 0 FROM favorites WHERE article_id = ?",userID,articleID).Scan(&n,&mine)
 return n,mine,err
}
''')
  # Drop both redundant count queries and place the hook before the response read.
  import re
  a=re.sub(r'// Get updated favorites count.*?article.FavoritesCount = favoritesCount', '// Snapshot below',a,flags=re.S)
  if mode=='mutant': a=source
 i=a.rindex('return s.buildArticleResponse(article, userID)')
 s.write_text(a if mode=='baseline' else a[:i]+hook+a[i:])
 print(mode,flush=True)
 p=subprocess.run(['go','test','-count=1','./internal/service','-run','^TestFavoriteReplay$','-v'],cwd='backend',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 print(p.stdout)
 if mode!='atomic' and ('inconsistent GET' not in p.stdout or (mode!='baseline' and 'inconsistent remove' not in p.stdout)): raise SystemExit('expected failure missing')
 s.write_text(source);r.write_text(repo)
 if p.returncode!=(0 if mode=='atomic' else 1): raise SystemExit('unexpected test result')
 expected_get = 'true 1' if mode == 'atomic' else 'true 0'
 expected_remove = 'false 0' if mode == 'baseline' else expected_get
 for label, value in [('favorite','true 1'),('get',expected_get),('remove',expected_remove)]:
  if not any(line.endswith(': '+label+' '+value) for line in p.stdout.splitlines()):
   raise SystemExit(f'{mode}: expected {label} {value}')
