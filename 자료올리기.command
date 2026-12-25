#!/bin/zsh
# 두 번 누르면 '소그룹자료' 폴더의 바뀐 파일을 홈페이지에 올린다.
cd "${0:A:h}" || exit 1
export PATH=/Library/Developer/CommandLineTools/usr/bin:$PATH   # Xcode 약관과 상관없이 쓰는 git
if ! git remote get-url origin >/dev/null 2>&1; then echo "아직 인터넷과 연결되지 않았습니다."; exit 1; fi
git add -A -- 소그룹자료
if git diff --cached --quiet; then echo "새로 바뀐 자료가 없습니다."; else
  echo "올릴 자료:"; git -c core.quotepath=false diff --cached --name-status
  git commit -qm "소그룹 자료 바꿈" || exit 1
fi
git pull -q --rebase --autostash origin main && git push -q origin main && echo "끝났습니다. 바뀐 자료가 있으면 몇 분 뒤 자료실에 나타납니다." || echo "올리지 못했습니다. 인터넷 연결을 확인해 주세요."
