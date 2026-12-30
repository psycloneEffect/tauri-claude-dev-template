/**
 * python/ を PyInstaller で 1 つの実行ファイルにし、Tauri の externalBin が求める名前
 * （src-tauri/binaries/python-sidecar-<target triple>）で置く。
 *
 * 出力が python/ のソースより新しければ何もしない。--force で必ず作り直す。
 */
import { execFileSync } from 'node:child_process';
import { copyFileSync, mkdirSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import process from 'node:process';

const NAME = 'python-sidecar';
const ROOT = path.resolve(import.meta.dirname, '..');
const PYTHON_DIR = path.join(ROOT, 'python');
const OUT_DIR = path.join(ROOT, 'src-tauri', 'binaries');

const log = (message) => process.stdout.write(`[sidecar] ${message}\n`);

/** ファイルなら更新日時、ディレクトリなら配下の最も新しい更新日時を返す。 */
function newestMtime(target) {
  const stat = statSync(target);
  if (!stat.isDirectory()) return stat.mtimeMs;
  return Math.max(
    0,
    ...readdirSync(target)
      .filter((name) => name !== '__pycache__')
      .map((name) => newestMtime(path.join(target, name))),
  );
}

const host = execFileSync('rustc', ['--print', 'host-tuple'], { encoding: 'utf8' }).trim();
// tauri dev / build から呼ばれたときは、Tauri がビルド対象を環境変数で渡す
const target = process.env.TAURI_ENV_TARGET_TRIPLE ?? host;
if (target !== host) {
  throw new Error(
    `PyInstaller はクロスビルドできません（host: ${host}, target: ${target}）。対象の OS / CPU 上でビルドしてください`,
  );
}

const ext = process.platform === 'win32' ? '.exe' : '';
const output = path.join(OUT_DIR, `${NAME}-${target}${ext}`);

const sources = ['src', 'entry.py', 'pyproject.toml', 'uv.lock', '.python-version'];
const newestSource = Math.max(
  statSync(import.meta.filename).mtimeMs,
  ...sources.map((source) => newestMtime(path.join(PYTHON_DIR, source))),
);
const outputStat = statSync(output, { throwIfNoEntry: false });

if (!process.argv.includes('--force') && outputStat && outputStat.mtimeMs > newestSource) {
  log(`最新です: ${path.relative(ROOT, output)}`);
} else {
  log(`ビルドします: ${path.relative(ROOT, output)}`);
  execFileSync(
    'uv',
    ['run', '--locked', 'pyinstaller', '--onefile', '--noconfirm', '--clean']
      .concat(['--log-level', 'WARN', '--specpath', 'build', '--name', NAME])
      .concat('entry.py'),
    { cwd: PYTHON_DIR, stdio: 'inherit' },
  );
  mkdirSync(OUT_DIR, { recursive: true });
  copyFileSync(path.join(PYTHON_DIR, 'dist', `${NAME}${ext}`), output);
  log('完了しました');
}
