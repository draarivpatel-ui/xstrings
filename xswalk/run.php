<?php
// PHP runner for xs-walk cases. Usage: php run.php <cases.jsonl> <out.jsonl>

function dec_str($a) {
    if (is_string($a)) return $a;
    if (is_array($a)) {
        if (isset($a['b64'])) return base64_decode($a['b64']);
        if (isset($a['rune'])) return mb_chr($a['rune'], 'UTF-8');
    }
    return "";
}

function enc_str($s) { return array("b64" => base64_encode($s)); }
function enc_strs($ss) { return array_map("enc_str", $ss); }

function run_case($c) {
    $fn = $c['fn'];
    $a = $c['args'];
    try {
        switch ($fn) {
            case 'Len':
                return array("result" => mb_strlen(dec_str($a[0]), 'UTF-8'));
            case 'Slice':
                $s = dec_str($a[0]); $start = $a[1]; $end = $a[2];
                if ($end < 0) return array("result" => enc_str(mb_substr($s, $start, null, 'UTF-8')));
                return array("result" => enc_str(mb_substr($s, $start, $end - $start, 'UTF-8')));
            case 'FirstRuneToUpper':
                $s = dec_str($a[0]);
                if (function_exists('mb_ucfirst')) return array("result" => enc_str(mb_ucfirst($s, 'UTF-8')));
                return array("result" => enc_str(ucfirst($s)));
            case 'FirstRuneToLower':
                $s = dec_str($a[0]);
                if (function_exists('mb_lcfirst')) return array("result" => enc_str(mb_lcfirst($s, 'UTF-8')));
                return array("result" => enc_str(lcfirst($s)));
            case 'Reverse':
                return array("result" => enc_str(strrev(dec_str($a[0]))));
            case 'Shuffle':
                return array("result" => enc_str(str_shuffle(dec_str($a[0]))));
            case 'WordCount':
                return array("result" => str_word_count(dec_str($a[0])));
            case 'LeftJustify':
                return array("result" => enc_str(str_pad(dec_str($a[0]), $a[1], dec_str($a[2]), STR_PAD_RIGHT)));
            case 'RightJustify':
                return array("result" => enc_str(str_pad(dec_str($a[0]), $a[1], dec_str($a[2]), STR_PAD_LEFT)));
            case 'Center':
                return array("result" => enc_str(str_pad(dec_str($a[0]), $a[1], dec_str($a[2]), STR_PAD_BOTH)));
            default:
                return array("skip" => "no php mapping for $fn");
        }
    } catch (Throwable $e) {
        return array("error" => get_class($e) . ": " . $e->getMessage());
    }
}

$in = fopen($argv[1], "r");
$out = fopen($argv[2], "w");
$n = 0;
while (($line = fgets($in)) !== false) {
    $line = trim($line);
    if ($line === "") continue;
    $c = json_decode($line, true);
    $r = run_case($c);
    $r["id"] = $c["id"];
    fwrite($out, json_encode($r) . "\n");
    $n++;
}
fclose($in);
fclose($out);
fwrite(STDERR, "php runner done: $n cases, php " . PHP_VERSION . "\n");
?>
