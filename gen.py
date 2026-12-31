import sys,json
N="telefon telefon_tolyq ekran montazh kamera papka koshiru bult silteme kadrlar habar dybys juldyz osu aqsha belgi suraq jurek saat syilyq nysana qulyp megafon ideya zymyran klient sebet noutbuk".split()
names=sys.argv[2].split() if len(sys.argv)>2 and sys.argv[2] else N
mode=sys.argv[1]
if mode=='still':
    g=[names[i::7] for i in range(7) if names[i::7]]; m=[{"k":" ".join(x)} for x in g]; cmd='for k in ${{ matrix.k }}; do python sala.py out 540 48 $k 0.6 3.0 || echo FAIL $k; done'
else:
    m=[{"k":x} for x in names]; cmd='python sala.py out 720 24 ${{ matrix.k }} && ffmpeg -v error -framerate 30 -i out/${{ matrix.k }}_%04d.png -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -preset veryslow -crf 19 -g 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 out/${{ matrix.k }}.mp4 && rm out/*.png'
open('.github/workflows/salu.yml','w').write(f'''name: salu
on:
  push:
    branches: [studio-salu]
permissions:
  contents: write
jobs:
  salu:
    runs-on: ubuntu-latest
    timeout-minutes: 340
    strategy:
      fail-fast: false
      matrix:
        include: {json.dumps(m)}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {{python-version: "3.11"}}
      - run: |
          sudo apt-get update -qq && sudo apt-get install -y -qq ffmpeg libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 >/dev/null
          pip install -q "bpy==4.5.*" --extra-index-url https://download.blender.org/pypi/ || pip install -q bpy
          mkdir -p out
      - run: |
          set -o pipefail
          ( {cmd} ) 2>&1 | grep -v "^Fra:\\|^Saved\\|^ Time" | tee "out/log_${{{{ strategy.job-index }}}}.txt"
      - uses: actions/upload-artifact@v4
        if: always()
        with: {{name: "n${{{{ strategy.job-index }}}}", path: out}}
  jina:
    needs: salu
    if: always()
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with: {{path: all, merge-multiple: true}}
      - run: |
          cd all && git init -q -b studio-natije . && git add -A && git -c user.name=salu -c user.email=salu@users.noreply.github.com commit -qm natije
          git push -qf "https://x-access-token:${{{{ github.token }}}}@github.com/${{{{ github.repository }}}}.git" studio-natije
''')
