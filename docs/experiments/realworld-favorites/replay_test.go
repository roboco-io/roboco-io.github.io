package service

import (
	"database/sql"
	"github.com/hands-on-vibe-coding/realworld-vibe-coding/backend/internal/repository"
	_ "github.com/mattn/go-sqlite3"
	"os"
	"path/filepath"
	"testing"
)

func TestFavoriteReplay(t *testing.T) {
	db, err := sql.Open("sqlite3", ":memory:")
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	db.SetMaxOpenConns(1)
	exec := func(q string) {
		if _, e := db.Exec(q); e != nil {
			t.Fatal(e)
		}
	}
	files, _ := filepath.Glob("../../migrations/*.sql")
	for _, f := range files {
		b, e := os.ReadFile(f)
		if e != nil {
			t.Fatal(e)
		}
		exec(string(b))
	}
	exec("INSERT INTO users(id,email,username,password_hash) VALUES(1,'a','a','x'); INSERT INTO articles(id,slug,title,description,body,author_id) VALUES(1,'one','one','d','b',1)")
	r := repository.NewArticleRepository(db)
	s := NewArticleService(r, repository.NewUserRepository(db), NewTagService(repository.NewTagRepository(db)))
	a, e := s.FavoriteArticle("one", 1)
	if e != nil {
		t.Fatal(e)
	}
	t.Log("favorite", a.Favorited, a.FavoritesCount)
	b, e := s.GetArticleBySlug("one", 1)
	if e != nil {
		t.Fatal(e)
	}
	t.Log("get", b.Favorited, b.FavoritesCount)
	if b.Favorited && b.FavoritesCount < 1 {
		t.Error("inconsistent GET")
	}
	c, e := s.UnfavoriteArticle("one", 1)
	if e != nil {
		t.Fatal(e)
	}
	t.Log("remove", c.Favorited, c.FavoritesCount)
	if c.Favorited && c.FavoritesCount < 1 {
		t.Error("inconsistent remove")
	}
}
