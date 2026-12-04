<?php
declare(strict_types=1);

/**
 * Compilador/renderizador mínimo del subconjunto Blade usado por este prototipo.
 * Permite previsualizar y validar las plantillas .blade.php de forma aislada con PHP CLI
 * sin instalar Laravel, Composer, Firebase ni Supabase.
 */
final class StandaloneBladeRenderer
{
    private string $viewsDir;

    public function __construct(string $viewsDir)
    {
        $this->viewsDir = rtrim($viewsDir, '/');
    }

    public function resolvePath(string $view): string
    {
        $relative = str_replace('.', '/', $view) . '.blade.php';
        $fullPath = $this->viewsDir . '/' . $relative;
        if (!is_file($fullPath)) {
            throw new RuntimeException("Vista Blade no encontrada: {$view} ({$fullPath})");
        }
        return $fullPath;
    }

    public function compileSource(string $source): string
    {
        // Comentarios Blade {{-- ... --}}
        $out = preg_replace('/\{\{--.*?--\}\}/s', '', $source) ?? $source;

        // @php ... @endphp
        $out = preg_replace('/@php\b(.*?)@endphp/s', '<?php $1 ?>', $out) ?? $out;

        // @extends('layout')
        $out = preg_replace('/@extends\(\s*[\'"]([^\'"]+)[\'"]\s*\)/', '<?php $__layout = \'$1\'; ?>', $out) ?? $out;

        // @section('name', 'inline value')
        $out = preg_replace(
            '/@section\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]*)[\'"]\s*\)/',
            '<?php $__sections[\'$1\'] = \'$2\'; ?>',
            $out
        ) ?? $out;

        // @section('name') ... @endsection
        $out = preg_replace('/@section\(\s*[\'"]([^\'"]+)[\'"]\s*\)/', '<?php $__sectionStack[] = \'$1\'; ob_start(); ?>', $out) ?? $out;
        $out = preg_replace('/@endsection\b/', '<?php $__sec = array_pop($__sectionStack); $__sections[$__sec] = ob_get_clean(); ?>', $out) ?? $out;

        // @yield('name', 'default') y @yield('name')
        $out = preg_replace(
            '/@yield\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]*)[\'"]\s*\)/',
            '<?php echo htmlspecialchars((string)($__sections[\'$1\'] ?? \'$2\'), ENT_QUOTES, \'UTF-8\'); ?>',
            $out
        ) ?? $out;
        $out = preg_replace(
            '/@yield\(\s*[\'"]([^\'"]+)[\'"]\s*\)/',
            '<?php echo (string)($__sections[\'$1\'] ?? \'\'); ?>',
            $out
        ) ?? $out;

        // @include('partial', [...]) y @include('partial')
        $out = preg_replace(
            '/@include\(\s*[\'"]([^\'"]+)[\'"]\s*,\s*(\[[^\)]*\])\s*\)/s',
            '<?php echo $__renderer->renderPartial(\'$1\', array_merge($__data, $2)); ?>',
            $out
        ) ?? $out;
        $out = preg_replace(
            '/@include\(\s*[\'"]([^\'"]+)[\'"]\s*\)/',
            '<?php echo $__renderer->renderPartial(\'$1\', $__data); ?>',
            $out
        ) ?? $out;

        // Control de flujo: @if(...), @elseif(...), @else, @endif (soporta paréntesis anidados simples)
        $out = preg_replace_callback('/@(if|elseif)\s*\(/', static function (array $m): string {
            return '<?php ' . $m[1] . '(';
        }, $out) ?? $out;

        // Cerrar condición @if / @elseif: buscar cierre balanceado de cada <?php if( / elseif(
        $out = self::closeBalancedConditionals($out);
        $out = preg_replace('/@else\b/', '<?php else: ?>', $out) ?? $out;
        $out = preg_replace('/@endif\b/', '<?php endif; ?>', $out) ?? $out;

        // Salida sin escapar {!! ... !!}
        $out = preg_replace('/\{!!\s*(.+?)\s*!!\}/s', '<?php echo (string)($1); ?>', $out) ?? $out;

        // Salida escapada {{ ... }}
        $out = preg_replace('/\{\{\s*(.+?)\s*\}\}/s', '<?php echo htmlspecialchars((string)($1), ENT_QUOTES, \'UTF-8\'); ?>', $out) ?? $out;

        return $out;
    }

    private static function closeBalancedConditionals(string $code): string
    {
        $result = '';
        $offset = 0;
        $len = strlen($code);
        while ($offset < $len) {
            $posIf = strpos($code, '<?php if(', $offset);
            $posElseIf = strpos($code, '<?php elseif(', $offset);
            if ($posIf === false && $posElseIf === false) {
                $result .= substr($code, $offset);
                break;
            }
            if ($posIf === false) {
                $pos = $posElseIf;
                $prefixLen = strlen('<?php elseif(');
            } elseif ($posElseIf === false) {
                $pos = $posIf;
                $prefixLen = strlen('<?php if(');
            } else {
                $pos = min($posIf, $posElseIf);
                $prefixLen = $pos === $posIf ? strlen('<?php if(') : strlen('<?php elseif(');
            }

            $result .= substr($code, $offset, $pos - $offset);
            $i = $pos + $prefixLen;
            $depth = 1;
            while ($i < $len && $depth > 0) {
                $ch = $code[$i];
                if ($ch === '(') {
                    $depth++;
                } elseif ($ch === ')') {
                    $depth--;
                }
                $i++;
            }
            $expr = substr($code, $pos, $i - $pos);
            $result .= $expr . ': ?>';
            $offset = $i;
        }
        return $result;
    }

    /**
     * @param array<string, mixed> $data
     */
    public function render(string $view, array $data = []): string
    {
        $sections = [];
        $layout = null;
        $body = $this->evaluateView($view, $data, $sections, $layout);
        if ($layout !== null) {
            $dummyLayout = null;
            return $this->evaluateView($layout, $data, $sections, $dummyLayout);
        }
        return $body;
    }

    /**
     * @param array<string, mixed> $data
     */
    public function renderPartial(string $view, array $data = []): string
    {
        $sections = [];
        $layout = null;
        return $this->evaluateView($view, $data, $sections, $layout);
    }

    /**
     * @param array<string, mixed> $data
     * @param array<string, string> $sections
     */
    private function evaluateView(string $view, array $data, array &$sections, ?string &$layout): string
    {
        $path = $this->resolvePath($view);
        $compiled = $this->compileSource((string)file_get_contents($path));

        $__renderer = $this;
        $__data = $data;
        $__sections = &$sections;
        $__sectionStack = [];
        $__layout = null;

        extract($data, EXTR_SKIP);

        ob_start();
        try {
            eval('?>' . $compiled);
        } catch (Throwable $e) {
            ob_end_clean();
            throw new RuntimeException("Error al renderizar vista {$view}: " . $e->getMessage(), 0, $e);
        }
        $output = (string)ob_get_clean();
        if ($__layout !== null) {
            $layout = $__layout;
        }
        return $output;
    }
}
