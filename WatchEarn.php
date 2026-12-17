#!/usr/bin/env php
<?php

error_reporting(E_ALL & ~E_NOTICE & ~E_WARNING);
date_default_timezone_set('Asia/Jakarta');

define('RED', "\x1b[38;5;203m");
define('GRN', "\x1b[38;5;114m");
define('YEL', "\x1b[38;5;179m");
define('BLU', "\x1b[38;5;39m");
define('MAG', "\x1b[38;5;170m");
define('CYN', "\x1b[38;5;39m");
define('WHT', "\x1b[38;5;255m");
define('ABU', "\x1b[38;5;245m");
define('ORG', "\x1b[38;5;208m");
define('RST', "\x1b[0m");
define('CLR', "\r\x1b[2K");
define('CD_MIN', 20);
define('CD_MAX', 30);

function self_dir(){
    $c=isset($_SERVER['SCRIPT_FILENAME']) ? $_SERVER['SCRIPT_FILENAME'] : ((isset($_SERVER['argv'][0])) ? $_SERVER['argv'][0] : 'bot.php');
    $rp=@realpath($c);
    if($rp===false || $rp==='') $rp=$c;
    $d=dirname($rp);
    if($d==='' || $d==='.' || !is_dir($d)) $d=getcwd();
    if(!is_writable($d)) $d=getcwd();
    return $d;
}
define('DIR_BASE', self_dir());
define('CONFIG_PATH', DIR_BASE.'/configwatchearn.json');
define('COOKIE_PATH', DIR_BASE.'/cookiewatchearn.txt');

$SPIN  = ['⣾⣽','⣽⣻','⣻⢿','⢿⡿','⡿⣟','⣟⣯','⣯⣷','⣷⣾'];
$SPIN1 = ['▁⣾','▂⣽','▃⣻','▄⢿','▅⡿','▆⣟','⣇⣯','█⣷','▇⣾','▆⣽','▅⣻','▄⢿','▃⡿','▂⣟','▁⣯'];
$DOTS  = ['▪','▪▪','▪▪▪','▪▪▪▪'];
$SYM   = ['🌘','🌗','🌖','🌕','🌔','🌓','🌒','🌑'];

$HOST='https://watchearn.vip';
$AV='https://aviso.bz/api/v1';
$UA='Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Mobile Safari/537.36';
$PLAT='Linux armv8l';
$UNIT='USD';
$YT_COOKIE='APISID=u4avEwmtGnAOZUWn/AI3SLI0L0DARdzPXk; CONSISTENCY=AO2o5cHfT5a8yOOZoCp0vzBrJ6KRFPa7VYRHvsza02EhxQOUIJpFbgpLfxoOWF0u4ZmSezP5JioW-1j5YdosW6RTrifnwPfio4pka09rfIW5X70HDMhnb6D9K4E; HSID=AFipwF9Vo3FtxU4l2; LOGIN_INFO=AFmmF2swRQIgCAMaZ1Gw4edeYsi4XwKcePb83paLSu1zoUanJsyFHpcCIQCc__g25CNtdMR081JNHW3kPR_RFx8fyhDkSgbMgy-Wjw:QUQ3MjNmeTVmendFTFN6MENXOGVBc3MyRGwwb0RIbE9xaWF4LXdjaHMwOHFuNUx3S0g1cWNwNmNZQ1laT2pyVVVlWjhLUjN0cWdOa3QyejQ0OV9nZW0tc2lGdW53SHoyQUllN2tNS3BMUUk5WXR5czNCYXRaV2h2UUpjcDd1bm9XcGFZQkg1dUtSc0tUVGZIYThiRGxfWDhMNFIxNlNUb1lB; NID=CuUBCAESlwEBktb8T7Ygx4c6tJU32ZJJyyBVMoufTAMqNz8kC1sPRU83mBT8SHasBus5Kcg1zyEWgM4xp-7bVmqqnjJal9cXsI58GrXKlFJAwcxlZ5CYJ0KMui9ihHF-nUG0Q3Js_TJYm9dOkKIC93jNAEVnU3L3v3xPNA17XbXm9AJmCM2lQ7jP-ZEgICVvl2oK1D-XcjvKyiTR1LGFKAEyRQFG1o4fJD0KteVkyQOZw9wFwZ1OSuB0aaxJ5QRFsyyYPqjv1IwpdAAGP4rJuM8AADnnaDbUJ5V8M7VCJcFkU9oRz_1tCw; PREF=tz=Asia.Jakarta&f7=100&f5=20000&f6=40000000&gl=ID; SAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; SID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfkxpYhgmhYKWn1IPGU84PkwACgYKARkSARUSFQHGX2MigG_AzGzEAGbVffune3aHQBoVAUF8yKqOifTriEqux4SZkI3AQGXE0076; SIDCC=APD_SKFoy-uSvVnSeOLxzBSuJ9koYFSxpoADB7Xls3G85udQ3kNwYX5rMQQIoFwmGW6-xf2MeXk; SSID=Am-pdRSLKPTwzQhsJ; ST-3opvp5=session_logininfo=AFmmF2swRQIgCAMaZ1Gw4edeYsi4XwKcePb83paLSu1zoUanJsyFHpcCIQCc__g25CNtdMR081JNHW3kPR_RFx8fyhDkSgbMgy-Wjw%3AQUQ3MjNmeTVmendFTFN6MENXOGVBc3MyRGwwb0RIbE9xaWF4LXdjaHMwOHFuNUx3S0g1cWNwNmNZQ1laT2pyVVVlWjhLUjN0cWdOa3QyejQ0OV9nZW0tc2lGdW53SHoyQUllN2tNS3BMUUk5WXR5czNCYXRaV2h2UUpjcDd1bm9XcGFZQkg1dUtSc0tUVGZIYThiRGxfWDhMNFIxNlNUb1lB; ST-hv1k6i=disableCache=true&itct=CAEQrtUHIhMImJyYjrjbmAMVsJtWAR1sIyxdygEE_RLY-g%3D%3D&csn=rPkQZRMuITSqP4Mt&session_logininfo=AFmmF2swRQIgCAMaZ1Gw4edeYsi4XwKcePb83paLSu1zoUanJsyFHpcCIQCc__g25CNtdMR081JNHW3kPR_RFx8fyhDkSgbMgy-Wjw%3AQUQ3MjNmeTVmendFTFN6MENXOGVBc3MyRGwwb0RIbE9xaWF4LXdjaHMwOHFuNUx3S0g1cWNwNmNZQ1laT2pyVVVlWjhLUjN0cWdOa3QyejQ0OV9nZW0tc2lGdW53SHoyQUllN2tNS3BMUUk5WXR5czNCYXRaV2h2UUpjcDd1bm9XcGFZQkg1dUtSc0tUVGZIYThiRGxfWDhMNFIxNlNUb1lB&endpoint=%7B%22clickTrackingParams%22%3A%22CAEQrtUHIhMImJyYjrjbmAMVsJtWAR1sIyxdygEE_RLY-g%3D%3D%22%2C%22commandMetadata%22%3A%7B%22webCommandMetadata%22%3A%7B%22url%22%3A%22%2F%3Fbp%3DwgUCEAE%253D%22%2C%22webPageType%22%3A%22WEB_PAGE_TYPE_BROWSE%22%2C%22rootVe%22%3A3854%2C%22apiUrl%22%3A%22%2Fyoutubei%2Fv1%2Fbrowse%22%7D%7D%2C%22browseEndpoint%22%3A%7B%22browseId%22%3A%22FEwhat_to_watch%22%2C%22params%22%3A%22wgUCEAE%253D%22%7D%7D; ST-yve142=session_logininfo=AFmmF2swRQIgCAMaZ1Gw4edeYsi4XwKcePb83paLSu1zoUanJsyFHpcCIQCc__g25CNtdMR081JNHW3kPR_RFx8fyhDkSgbMgy-Wjw%3AQUQ3MjNmeTVmendFTFN6MENXOGVBc3MyRGwwb0RIbE9xaWF4LXdjaHMwOHFuNUx3S0g1cWNwNmNZQ1laT2pyVVVlWjhLUjN0cWdOa3QyejQ0OV9nZW0tc2lGdW53SHoyQUllN2tNS3BMUUk5WXR5czNCYXRaV2h2UUpjcDd1bm9XcGFZQkg1dUtSc0tUVGZIYThiRGxfWDhMNFIxNlNUb1lB; VISITOR_INFO1_LIVE=NXnQpfwmblk; VISITOR_PRIVACY_METADATA=CgJJRBIEGgAgPw%3D%3D; __Secure-1PAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; __Secure-1PSID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfNFIWyTIb8HRoIcolFt43uwACgYKARoSARUSFQHGX2MiCHOOPObhTTYbhYq8W_ucPxoVAUF8yKpoHTYvYuhYLHMD3-xrnbJJ0076; __Secure-1PSIDCC=APD_SKFX1r9SeltLCu51iWUJOQJ4KB6fqY7Ji6l7JvlXjQEpB_Ta-2QV4V30dozxxX201--9gQ; __Secure-1PSIDTS=sidts-CjEBHe78ge5puIJUkeSi4I1eWA3xHkMgttTTq_RQoIIix62RfLkRJ85KnrIVoUtOyyRvEAA; __Secure-3PAPISID=dnDGTNZHRCDTmTgl/AfpQ0LgpLOtt4D5jQ; __Secure-3PSID=g.a000Fwm_34p4Oc7PA1DWU1atIVHMz1wlVcCF4-5ZZ1ByyvFkvQMfDKcjgstIxLjmauvfNma-lwACgYKAYASARUSFQHGX2MiN1aOfgxCN439tdYwMUWPARoVAUF8yKrEWYiV3hKq4-I53ATNEVgY0076; __Secure-3PSIDCC=APD_SKEW-D8soFnGF-ZKjrAq2zEdGSxToIWYiKa3wmYaZfaFpoatpvY5wAaOCog3BG94z7NvsHU; __Secure-3PSIDTS=sidts-CjEBHe78ge5puIJUkeSi4I1eWA3xHkMgttTTq_RQoIIix62RfLkRJ85KnrIVoUtOyyRvEAA; __Secure-BUCKET=CLEH; __Secure-YNID=CuMBCAUSlQEBDB6PDFc8CjIJ6FWOh8V2GG8b7dR34VUZ6RR7-jvjNBtw9sFQT86GZv8DH8zE-RT8cVNs9oyJu6m28-Bg-ZULGYyi2UC5lNkm3BdyVHVuJMDk9XvW0_VZbvfAQOHDR2d6_8ewAhFkQTWtIfl6HCA0PDDlYyu6OAcs6zdDx7p-NXwlC0_7RMouuxDwCDAPqp6sVJxmmigFMkUBHFj1aqvyNj0HhVelorihiatyHW2qyLfpTNq6tqz7CTKEuuqn9Jnw_p6emnG7Kzh7MlmT0D-bkLvGb2aQ-J5xKNlUiQw; _ga=GA1.1.1431169389.1781199730; _ga_5JSYX2Q357=GS2.1.s1781199730$o1$g1$t1781199760$j30$l0$h0; _ga_5RPMD1E2GM=GS2.1.s1781199730$o1$g1$t1781199800$j60$l0$h0';

$PROVIDERS=[
    'skibidixxx'=>['id'=>'skibidixxx','name'=>'Skibidixxx','in'=>'https://api.waryono.my.id/in.php','res'=>'https://api.waryono.my.id/res.php','method'=>'turnstile'],
];

function ts(){ return date('H:i:s'); }
function usd($n){ return number_format((float)$n,5,'.',''); }
function fmt($n,$d=6){ return number_format((float)$n,$d,'.',''); }
function clear_screen(){ echo "\x1b[2J\x1b[3J\x1b[H"; }

function logline($msg,$tag='i'){
    $ic=['i'=>CYN.'»'.RST,'ok'=>GRN.'✓'.RST,'er'=>RED.'✗'.RST,'wr'=>RED.'⚠'.RST,
          'in'=>BLU.'●'.RST,'or'=>ORG.'●'.RST,'dbg'=>MAG.'⚙'.RST][$tag] ?? CYN.'»'.RST;
    $col=($tag==='er'||$tag==='wr') ? RED : WHT;
    echo CLR.WHT.'['.ts().']'.RST.' '.$ic.' '.$col.$msg.RST."\n";
}

function err_blink($code,$ms=900){
    if(stopped()) return;
    echo CLR.RED.$code.RST;
    flush();
    $end=microtime(true)+($ms/1000);
    while(microtime(true)<$end){ if(stopped()) break; usleep(50000); }
    echo CLR;
}

function prompt($q){
    static $fp=null;
    if($fp===null) $fp=fopen('php://stdin','r');
    echo $q;
    $line=fgets($fp);
    if($line===false){ if(stopped()) return ''; $GLOBALS['_EOF']=true; return ''; }
    return trim($line);
}

function need_input(){
    if(!empty($GLOBALS['_EOF'])){
        echo CLR.RED.'Input tidak tersedia. Jalankan langsung di terminal.'.RST."\n";
        exit(1);
    }
}

$GLOBALS['STOP']=false; $GLOBALS['STOP_N']=0;
function on_ctrl_c(){
    if(!$GLOBALS['STOP']){ $GLOBALS['STOP']=true; $GLOBALS['STOP_N']=1; echo CLR; }
    else { echo CLR; exit(0); }
}
function stop_init(){
    if(function_exists('pcntl_async_signals') && function_exists('pcntl_signal')){
        pcntl_async_signals(true); pcntl_signal(SIGINT,'on_ctrl_c'); return true;
    }
    return false;
}
function stopped(){ return !empty($GLOBALS['STOP']); }

function spin($label,$secs,$mode='countdown'){
    global $SPIN,$SPIN1,$SYM,$DOTS;
    $secs=(int)ceil((float)$secs);
    if($secs<=0) return;
    $start=microtime(true); $i=0;
    while(true){
        if(stopped()) break;
        if($i>0 && ($i%900)===0) keep_alive();
        $el=(int)(microtime(true)-$start);
        $left=$secs-$el;
        if($left<=0) break;
        $disp=$mode==='countdown' ? $left : $el;
        $mm=str_pad(floor($disp/60),2,'0',STR_PAD_LEFT);
        $ss=str_pad($disp%60,2,'0',STR_PAD_LEFT);
        $pct=$mode==='countdown' ? (int)round((($secs-$left)/max(1,$secs))*100) : min(100,(int)round($el/max(1,$secs)*100));
        $c1=random_int(1,7); $c2=random_int(1,7);
        $dot=$DOTS[$el%4];
        echo CLR.' '."\x1b[1;3{$c1}m".' '.$SPIN[$i%8]."\x1b[1;37m".' '.$label.' '
            ."\x1b[1;31m".$mm.':'.$ss."\x1b[1;3{$c2}m".' '.$SYM[$i%8].' '.$SPIN1[$i%15]
            ."\x1b[1;37m".' '.$pct.'%'."\x1b[1;33m".' '.$dot.RST;
        flush(); $i++;
        usleep(100000);
    }
    echo CLR;
}
function spin_wait($label,$secs){ spin($label,$secs,'countdown'); }

function req($url,$o=[]){
    global $UA,$HOST;
    $h=['User-Agent: '.$UA,
        'Accept: application/json, text/html;q=0.9,*/*;q=0.8',
        'Accept-Language: en-US,en;q=0.9'];
    if(!empty($o['json'])) $h[]='Content-Type: application/json';
    if(!empty($o['xhr'])){ $h[]='X-Requested-With: XMLHttpRequest'; $h[1]='Accept: application/json'; }
    if(!empty($o['referer'])) $h[]='Referer: '.$o['referer'];
    if(!empty($o['xcsrf'])) $h[]='X-CSRF-TOKEN: '.$o['xcsrf'];
    if(!empty($o['apikey'])) $h[]='X-API-Key: '.$o['apikey'];
    $body=null; $info=['code'=>0,'url'=>$url,'err'=>'','final'=>$url];
    for($try=1;$try<=3;$try++){
        $ch=curl_init($url);
        $opts=[
            CURLOPT_RETURNTRANSFER=>1,
            CURLOPT_FOLLOWLOCATION=>!empty($o['follow']),
            CURLOPT_COOKIEJAR=>COOKIE_PATH, CURLOPT_COOKIEFILE=>COOKIE_PATH,
            CURLOPT_HTTPHEADER=>$h,
            CURLOPT_TIMEOUT=>$o['timeout'] ?? 60,
            CURLOPT_CONNECTTIMEOUT=>25,
            CURLOPT_ENCODING=>'',
            CURLOPT_NOSIGNAL=>1,
            CURLOPT_SSL_VERIFYPEER=>0,
            CURLOPT_SSL_VERIFYHOST=>0,
        ];
        curl_setopt_array($ch,$opts);
        if(isset($o['post'])){
            curl_setopt($ch,CURLOPT_POST,1);
            curl_setopt($ch,CURLOPT_POSTFIELDS, is_array($o['post']) ? json_encode($o['post']) : $o['post']);
        }
        $body=curl_exec($ch);
        $err=curl_error($ch);
        $info=['code'=>(int)curl_getinfo($ch,CURLINFO_HTTP_CODE),
               'final'=>curl_getinfo($ch,CURLINFO_EFFECTIVE_URL),
               'err'=>$err];
        if(PHP_VERSION_ID<80500) curl_close($ch); else unset($ch);
        if($body!==false && $info['code']>0) return [$body,$info];
        if($try<3) logline('Retry '.$try.'/3'.($err!==''?' ('.$err.')':' (no response)'),'dbg');
        usleep(500000);
    }
    return [$body,$info];
}

function nap($secs){
    $end=microtime(true)+(float)$secs;
    while(microtime(true)<$end){ if(stopped()) return; usleep(250000); }
}
function http_hint($code){
    $c=(int)$code;
    if($c===0) return 'jaringan mati / timeout';
    if($c===400) return 'request ditolak server';
    if($c===401) return 'sesi habis / belum login';
    if($c===403) return 'akses ditolak (akun/banned)';
    if($c===404) return 'endpoint tidak ada';
    if($c===419) return 'CSRF kedaluwarsa';
    if($c===422) return 'data tidak valid';
    if($c===429) return 'rate limit';
    if($c>=500) return 'server error';
    return '';
}
function web_err_map(){
    return [
        'Complete the security check'=>'captcha belum lolos',
        'Verification failed'=>'captcha ditolak server',
        'Too Many Attempts'=>'rate limit login',
        'Too Many Requests'=>'rate limit',
        'banned'=>'akun dibanned',
        'suspended'=>'akun disuspend',
        'not available'=>'task tidak tersedia',
        'already'=>'task sudah dikerjakan',
        'expired'=>'task kedaluwarsa',
        'Unauthenticated'=>'sesi habis',
        'Unauthorized'=>'sesi habis',
        'CSRF token mismatch'=>'token CSRF salah',
        'Page Expired'=>'halaman kedaluwarsa',
        'Internal Server Error'=>'server error',
    ];
}
function web_msg($msg){
    $m=trim(preg_replace('/\s+/u',' ',(string)$msg));
    if($m==='') return '';
    foreach(web_err_map() as $k=>$id){ if(stripos($m,$k)!==false) return $id; }
    return $m;
}

function load_cfg(){
    $def=[
        'provider'=>'skibidixxx',
        'apikey'=>'f7457613bf1330fe8086b923de6dbccd',
        'apikeys'=>['skibidixxx'=>'f7457613bf1330fe8086b923de6dbccd'],
        'email'=>'zalmanhavic@gmail.com',
        'password'=>'1januari2013',
    ];
    if(!file_exists(CONFIG_PATH)) return $def;
    $j=json_decode((string)file_get_contents(CONFIG_PATH),true);
    if(!is_array($j)) return $def;
    $j['provider']=!empty($j['provider']) ? $j['provider'] : $def['provider'];
    $j['apikeys']=!empty($j['apikeys']) ? $j['apikeys'] : $def['apikeys'];
    $j['apikey']=!empty($j['apikey']) ? $j['apikey'] : $def['apikey'];
    $j['email']=!empty($j['email']) ? $j['email'] : $def['email'];
    $j['password']=!empty($j['password']) ? $j['password'] : $def['password'];
    return $j;
}
function save_cfg($patch){
    $cur=load_cfg();
    foreach($patch as $k=>$v){ $cur[$k]=$v; }
    if(isset($patch['apikey']) && $patch['apikey']!=='') $cur['apikeys'][$cur['provider']]=$patch['apikey'];
    @file_put_contents(CONFIG_PATH,json_encode($cur,JSON_PRETTY_PRINT|JSON_UNESCAPED_SLASHES));
    return $cur;
}
function api_key(){ return $GLOBALS['CFG']['apikey'] ?? ''; }
function solver_in(){ $p=$GLOBALS['CFG']['provider'] ?? 'skibidixxx'; return $GLOBALS['PROVIDERS'][$p]['in'] ?? $GLOBALS['PROVIDERS']['skibidixxx']['in']; }
function solver_res(){ $p=$GLOBALS['CFG']['provider'] ?? 'skibidixxx'; return $GLOBALS['PROVIDERS'][$p]['res'] ?? $GLOBALS['PROVIDERS']['skibidixxx']['res']; }

function solver_err_map(){
    return [
        'ERROR_KEY_DOES_NOT_EXIST'=>['fatal','API key tidak diisi'],
        'ERROR_WRONG_USER_KEY'=>['fatal','API key tidak valid'],
        'ERROR_ZERO_BALANCE'=>['fatal','Saldo solver habis'],
        'ERROR_NO_SUCH_METHOD'=>['fatal','Method tidak dikenali'],
        'ERROR_BAD_PARAMETERS'=>['fatal','Parameter tidak lengkap'],
        'ERROR_METHOD_NOT_SPECIFIED'=>['fatal','Method tidak diisi'],
        'ERROR_WRONG_METHOD'=>['fatal','HTTP method salah'],
        'ERROR_BAD_REQUEST'=>['fatal','Request ditolak solver'],
        'ERROR_EMPTY_IMAGE'=>['fatal','Gambar kosong'],
        'ERROR_URL_EMPTY'=>['fatal','URL wajib diisi'],
        'ERROR_KEY_NOT_FOUND'=>['fatal','Key tidak ditemukan'],
        'ERROR_IP_NOT_ALLOWED'=>['fatal','IP diblokir solver'],
        'ERROR_ACCOUNT_BANNED'=>['fatal','Akun solver dibanned'],
        'ERROR_REQUEST_COOLDOWN'=>['rate','Cooldown solver'],
        'ERROR_TOO_MANY_REQUESTS'=>['rate','Rate limit solver'],
        'ERROR_RATE_LIMIT'=>['rate','Rate limit solver'],
        'ERROR_NO_SLOT_AVAILABLE'=>['rate','Slot solver penuh'],
        'ERROR_SLOT_NOT_AVAILABLE'=>['rate','Slot solver penuh'],
        'ERROR_DATABASE_CONNECTION_FAILED'=>['retry','DB solver error'],
        'Database connection failed'=>['retry','DB solver error'],
        'ERROR_INTERNAL_SERVER'=>['retry','Server solver error'],
        'INTERNAL_SERVER_ERROR'=>['retry','Server solver error'],
        'INTENAL_SERVER_ERROR'=>['retry','Server solver error'],
        'ERROR_SERVER_ERROR'=>['retry','Server solver error'],
        'ERROR_UNKNOWN'=>['retry','Error solver tidak dikenal'],
        'ngelek'=>['retry','Koneksi solver putus'],
        'CAPCHA_NOT_READY'=>['wait','Captcha belum selesai'],
        'CAPTCHA_NOT_READY'=>['wait','Captcha belum selesai'],
        'ERROR_SOLVE_PENDING'=>['wait','Captcha belum selesai'],
        'ERROR_CAPTCHA_UNSOLVABLE'=>['retry','Captcha gagal diselesaikan'],
        'ERROR_CAPTCHA_TIMEOUT'=>['retry','Captcha timeout'],
        'WRONG_CAPTCHA_ID'=>['retry','ID request tidak ditemukan'],
    ];
}
function classify_solver($code){
    $m=solver_err_map(); $k=trim((string)$code);
    return $m[$k] ?? null;
}
function code_label($code){
    $c=trim((string)$code);
    return $c==='CAPTCHA_NOT_READY' ? 'CAPCHA_NOT_READY' : $c;
}
function parse_solver($raw){
    $raw=trim((string)$raw);
    if($raw==='') return null;
    $j=json_decode($raw,true);
    if(is_array($j) && isset($j['status']) && isset($j['request'])) return $j;
    if(strncasecmp($raw,'OK|',3)===0 && strlen($raw)>3) return ['status'=>1,'request'=>substr($raw,3)];
    if(classify_solver($raw)) return ['status'=>0,'request'=>$raw];
    return null;
}
function sol_tok($t){
    $t=trim((string)$t);
    if(strncasecmp($t,'OK|',3)===0) $t=trim(substr($t,3));
    if(strlen($t)<100) return '';
    if(!preg_match('/^[A-Za-z0-9._~+\/=\-]+$/',$t)) return '';
    if(preg_match('/^(ERROR|CAPCHA|WRONG|OK|INTERNAL)/i',$t)) return '';
    return $t;
}

function solve_turnstile($sitekey,$action){
    $key=api_key();
    if($key===''){ logline('Apikey solver kosong','er'); return null; }
    for($attempt=1;!stopped();$attempt++){
        if(stopped()) return null;
        $p=['apikey'=>$key,'methods'=>'turnstile','domain'=>$GLOBALS['HOST'],'sitekey'=>$sitekey,'json'=>1];
        if($action!=='') $p['action']=$action;
        $ch=curl_init(solver_in());
        curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>1,CURLOPT_POST=>1,
            CURLOPT_POSTFIELDS=>json_encode($p),
            CURLOPT_HTTPHEADER=>['Content-Type: application/json'],
            CURLOPT_TIMEOUT=>60,CURLOPT_SSL_VERIFYPEER=>0,CURLOPT_SSL_VERIFYHOST=>0]);
        $out=curl_exec($ch);
        if(PHP_VERSION_ID<80500) curl_close($ch);
        $sub=parse_solver($out);
        if(!$sub || (int)$sub['status']!==1){
            $code=is_array($sub) ? (string)$sub['request'] : 'ERROR_UNKNOWN';
            $inf=classify_solver($code);
            if($inf && $inf[0]==='fatal'){ logline($code.' - '.$inf[1],'er'); return null; }
            if($inf && $inf[0]==='wait'){ err_blink(code_label($code)); continue; }
            if($inf && $inf[0]==='rate'){ spin_wait('Waiting...',20); continue; }
            spin_wait('Turnstile',4); continue;
        }
        $id=(string)$sub['request'];
        if($id==='' || $id==='0' || preg_match('/^[A-Z_]{4,}$/',$id)){ spin_wait('Turnstile',3); continue; }
        $again=false;
        $deadline=time()+300;
        while(time()<$deadline){
            if(stopped()) return null;
            spin_wait('Turnstile',3);
            $r=@file_get_contents(solver_res().'?apikey='.urlencode($key).'&action=get&id='.urlencode($id).'&json=1');
            $res=parse_solver($r);
            if(!$res){ continue; }
            if((int)$res['status']===1){
                $tok=sol_tok((string)$res['request']);
                if($tok!=='') return $tok;
                $again=true; break;
            }
            $code=(string)$res['request'];
            $inf=classify_solver($code);
            if($inf && $inf[0]==='wait'){ err_blink(code_label($code)); continue; }
            if($code==='ERROR_CAPTCHA_UNSOLVABLE'){ err_blink(code_label($code),1200); $again=true; break; }
            if($inf && $inf[0]==='rate'){ spin_wait('Waiting...',20); $again=true; break; }
            if($inf && $inf[0]==='fatal'){ logline($code.' - '.$inf[1],'er'); return null; }
            $again=true; break;
        }
        if(stopped()) return null;
        spin_wait('Turnstile',min(20,3*$attempt));
    }
    return null;
}

function is_signin($html){
    return stripos($html,'id="auth-form"')!==false || stripos($html,'Sign In - WatchEarn')!==false;
}

function login_watch(){
    $cfg=$GLOBALS['CFG'];
    if(($cfg['email'] ?? '')==='' || ($cfg['password'] ?? '')==='') return false;
    logline('Login','dbg');
    for($try=1;$try<=3 && !stopped();$try++){
        [$b,$i]=req($GLOBALS['HOST'].'/signin',['timeout'=>40]);
        if($i['code']!==200){
            logline('Halaman login HTTP '.$i['code'].' ('.http_hint($i['code']).')','wr');
            if($i['code']===429){ nap(60); return false; }
            spin_wait('Waiting...',5); continue;
        }
        preg_match('/name="_token" value="([^"]+)"/',$b,$m); $tok=$m[1] ?? '';
        preg_match('/data-auth-turnstile="([^"]+)" data-scope="([^"]+)"/',$b,$sk);
        if($tok==='' || empty($sk[1])){ logline('Token/sitekey login tidak ketemu','wr'); spin_wait('Waiting...',5); continue; }
        $ts=solve_turnstile($sk[1],$sk[2]);
        if($ts===null){ logline('Captcha login gagal','er'); spin_wait('Waiting...',5); continue; }
        [$cb,$ci]=req($GLOBALS['HOST'].'/captcha/check',['post'=>http_build_query(['scope'=>$sk[2],'token'=>$ts]),
            'xcsrf'=>$tok,'xhr'=>1,'referer'=>$GLOBALS['HOST'].'/signin','timeout'=>40]);
        $cj=json_decode((string)$cb,true);
        if($ci['code']===419){ logline('CSRF kedaluwarsa — ambil token baru','wr'); spin_wait('Waiting...',3); continue; }
        if($ci['code']===429){ logline('Rate limit captcha — jeda 30s','wr'); nap(30); continue; }
        if($ci['code']!==200 || !is_array($cj) || empty($cj['ok'])){
            $msg=is_array($cj) ? (string)($cj['message'] ?? '') : '';
            err_blink('CAPTCHA REJECTED',1200);
            if($msg!=='') logline(web_msg($msg),'wr');
            spin_wait('Waiting...',5); continue;
        }
        [$lb,$li]=req($GLOBALS['HOST'].'/account/signin',['post'=>http_build_query(['_token'=>$tok,'email'=>$cfg['email'],'password'=>$cfg['password']]),
            'xhr'=>1,'referer'=>$GLOBALS['HOST'].'/signin','timeout'=>40]);
        $lj=json_decode((string)$lb,true);
        if($li['code']===200 && is_array($lj) && isset($lj['redirect'])) return true;
        $msg=is_array($lj) ? (string)($lj['message'] ?? '') : '';
        if($li['code']===429){ logline('Rate limit login — jeda 60s','wr'); nap(60); return false; }
        if($li['code']===419){ logline('CSRF kedaluwarsa — ulang','wr'); spin_wait('Waiting...',3); continue; }
        if($li['code']===422){ logline('Kredensial/captcha ditolak'.($msg!==''?' — '.web_msg($msg):''),'wr'); spin_wait('Waiting...',5); continue; }
        logline('Login gagal'.($msg!==''?' — '.web_msg($msg):' (HTTP '.$li['code'].')'),'wr');
        spin_wait('Waiting...',5);
    }
    return false;
}

function logged_in(){
    [$b,$i]=req($GLOBALS['HOST'].'/watch',['timeout'=>40]);
    if($i['code']!==200) return false;
    if(is_signin($b)) return false;
    return stripos($b,'data-balance')!==false;
}

function ensure_login(){
    $GLOBALS['CFG']=$GLOBALS['CFG'] ?? load_cfg();
    if(logged_in()){ $GLOBALS['_KA_T']=time(); return true; }
    if(login_watch()){
        logline('Session ready.','ok');
        $GLOBALS['_LF']=0;
        $GLOBALS['_KA_T']=time();
        return true;
    }
    $GLOBALS['_LF']=(int)($GLOBALS['_LF'] ?? 0)+1;
    if($GLOBALS['_LF']>=3){
        logline('Login gagal '.$GLOBALS['_LF'].'x — jeda 60s. Cek email/password/apikey di config.','wr');
        nap(60); $GLOBALS['_LF']=0;
    }
    return false;
}

function keep_alive($force=false){
    $now=time();
    if(!$force && ($now-(int)($GLOBALS['_KA_T'] ?? 0))<120) return true;
    if(logged_in()){ $GLOBALS['_KA_T']=$now; return true; }
    return ensure_login();
}

function balance(){
    [$b,$i]=req($GLOBALS['HOST'].'/watch',['timeout'=>40]);
    if($i['code']!==200 || is_signin($b)) return null;
    if(preg_match('/data-balance>\$?([0-9.]+)</',$b,$m)) return (float)$m[1];
    return null;
}
function show_balance($new=false){
    $v=balance();
    if($v===null) return null;
    $lbl=$new ? 'New Balance: ' : 'Balance: ';
    echo CLR.WHT.'['.ts().']'.RST.' '.ORG.'●'.RST.' '.YEL.$lbl.CYN.'$'.fmt($v).RST."\n";
    $GLOBALS['_LASTBAL']=$v;
    return $v;
}

function av_keys(){
    if(!empty($GLOBALS['_AVK'])) return $GLOBALS['_AVK'];
    [$b,$i]=req($GLOBALS['HOST'].'/integrations/aviso/widget',['timeout'=>40,'referer'=>$GLOBALS['HOST'].'/watch/']);
    if($i['code']!==200) return null;
    preg_match('/data-api-endpoint="([^"]+)"/',$b,$m1);
    preg_match('/data-api-key="([^"]+)"/',$b,$m2);
    preg_match('/data-user-hash="([^"]+)"/',$b,$m3);
    preg_match('/data-user-id="([^"]+)"/',$b,$m4);
    preg_match('/data-user-sig="([^"]+)"/',$b,$m5);
    if(empty($m2[1]) || empty($m3[1])) return null;
    $GLOBALS['_AVK']=[
        'ep'=>rtrim($m1[1] ?? $GLOBALS['AV'],'/'),
        'key'=>$m2[1],
        'hash'=>strtolower($m3[1]),
        'uid'=>$m4[1] ?? '',
        'sig'=>$m5[1] ?? '',
    ];
    return $GLOBALS['_AVK'];
}

function av_call($path,$body=null,$query=''){
    for($try=1;$try<=2;$try++){
        $k=av_keys();
        if($k===null){
            $GLOBALS['_AVCODE']='widget_unavailable';
            if($try===1 && ensure_login()) continue;
            return ['_code'=>0,'error'=>'widget gagal dimuat'];
        }
        $url=$k['ep'].$path.$query;
        [$b,$i]=req($url,['post'=>$body,'json'=>($body!==null),'apikey'=>$k['key'],
            'referer'=>$GLOBALS['HOST'].'/watch/','timeout'=>45,'xhr'=>true]);
        $j=json_decode((string)$b,true);
        if(!is_array($j)) return ['_code'=>$i['code'],'error'=>web_msg(substr((string)$b,0,200))];
        $j['_code']=$i['code'];
        if(isset($j['code'])) $GLOBALS['_AVCODE']=(string)$j['code'];
        if($i['code']===429){ $GLOBALS['_AVCODE']='too_many_requests'; nap(20); }
        $banned=isset($j['code']) && $j['code']==='user_banned';
        if(!$banned && ($i['code']===401 || $i['code']===403) && $try===1){
            logline('Sesi Aviso habis — login ulang','wr');
            $GLOBALS['_AVK']=null;
            if(ensure_login()) continue;
        }
        return $j;
    }
    return ['_code'=>0,'error'=>'request gagal'];
}

function av_available(){
    $k=av_keys();
    if($k===null) return null;
    $q='?hash='.urlencode($k['hash']).'&platform='.urlencode($GLOBALS['PLAT']);
    $d=av_call('/youtube/tasks/available',null,$q);
    if(isset($d['code']) && $d['code']!=='') return null;
    if(isset($d['error'])) return null;
    $tasks=[];
    foreach(['like','sub','ads'] as $tp){
        if(!empty($d[$tp]) && is_array($d[$tp])){
            foreach($d[$tp] as $t){
                if(!is_array($t)) continue;
                if(empty($t['type'])) $t['type']=$tp;
                $tasks[]=$t;
            }
        }
    }
    return $tasks;
}

function yt_sapisid($cookie){
    if(preg_match('/(?:^|;\s*)SAPISID=([^;]+)/',$cookie,$m)) return trim($m[1]);
    if(preg_match('/(?:^|;\s*)__Secure-3PAPISID=([^;]+)/',$cookie,$m)) return trim($m[1]);
    if(preg_match('/(?:^|;\s*)__Secure-1PAPISID=([^;]+)/',$cookie,$m)) return trim($m[1]);
    return '';
}

function yt_innertube($endpoint,$payload){
    $cookie=(string)($GLOBALS['YT_COOKIE'] ?? '');
    if($cookie==='') return ['ok'=>false,'err'=>'YT_COOKIE kosong'];
    $sapisid=yt_sapisid($cookie);
    if($sapisid==='') return ['ok'=>false,'err'=>'SAPISID tidak ditemukan di cookie'];
    $ts=time();
    $origin='https://www.youtube.com';
    $hash=sha1($ts.' '.$sapisid.' '.$origin);
    $body=json_encode([
        'context'=>[
            'client'=>[
                'clientName'=>'WEB',
                'clientVersion'=>'2.20250101.00.00',
                'hl'=>'id',
                'gl'=>'ID',
            ],
        ],
    ] + $payload);
    $ch=curl_init($origin.'/youtubei/v1/'.$endpoint);
    curl_setopt_array($ch,[
        CURLOPT_RETURNTRANSFER=>1,
        CURLOPT_POST=>1,
        CURLOPT_POSTFIELDS=>$body,
        CURLOPT_TIMEOUT=>20,
        CURLOPT_SSL_VERIFYPEER=>0,
        CURLOPT_SSL_VERIFYHOST=>0,
        CURLOPT_HTTPHEADER=>[
            'Content-Type: application/json',
            'Cookie: '.$cookie,
            'Authorization: SAPISIDHASH '.$ts.'_'.$hash,
            'Origin: '.$origin,
            'Referer: '.$origin.'/',
            'X-Origin: '.$origin,
            'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        ],
    ]);
    $resp=curl_exec($ch);
    $code=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE);
    $err=curl_error($ch);
    curl_close($ch);
    if($resp===false) return ['ok'=>false,'err'=>$err!==''?$err:'curl error'];
    $j=json_decode($resp,true);
    if($code>=200 && $code<300 && is_array($j) && empty($j['error'])){
        return ['ok'=>true,'data'=>$j];
    }
    $msg=is_array($j) ? ($j['error']['message'] ?? 'HTTP '.$code) : 'HTTP '.$code;
    return ['ok'=>false,'err'=>$msg];
}

function yt_like($videoId){
    return yt_innertube('like/like',['target'=>['videoId'=>$videoId]]);
}

function yt_subscribe($channelId){
    return yt_innertube('subscription/subscribe',['channelIds'=>[$channelId]]);
}

function yt_extract_id($task,$type){
    if($type==='like'){
        foreach(['videoId','video_id','ytId','targetId'] as $k){
            if(!empty($task[$k])) return (string)$task[$k];
        }
        $url=(string)($task['url'] ?? $task['link'] ?? $task['targetUrl'] ?? '');
        if(preg_match('/(?:v=|youtu\.be\/|shorts\/)([A-Za-z0-9_-]{11})/',$url,$m)) return $m[1];
    }elseif($type==='sub'){
        foreach(['channelId','channel_id','ytId','targetId'] as $k){
            if(!empty($task[$k])) return (string)$task[$k];
        }
        $url=(string)($task['url'] ?? $task['link'] ?? $task['targetUrl'] ?? '');
        if(preg_match('/channel\/(UC[A-Za-z0-9_-]+)/',$url,$m)) return $m[1];
    }
    return '';
}

function av_start($task){
    $k=av_keys();
    if($k===null) return null;
    return av_call('/youtube/tasks/start',[
        'taskId'=>(int)$task['id'],'hash'=>$k['hash'],'username'=>null,'email'=>null,
        'ip'=>null,'userAgent'=>$GLOBALS['UA'],'type'=>($task['type'] ?? 'ads'),
        'platform'=>$GLOBALS['PLAT'],'userId'=>$k['uid'],'userSig'=>$k['sig'],
    ]);
}
function av_timer($att){ return av_call('/youtube/tasks/timer-status',['attemptId'=>$att]); }
function av_complete($att){ return av_call('/youtube/tasks/complete',['attemptId'=>$att]); }

function pick_task($ads){
    $best=null; $bestRate=0;
    foreach($ads as $t){
        if(!empty($t['inProgress'])) continue;
        $dur=(float)($t['duration'] ?? 0);
        $amt=(float)($t['amount'] ?? 0);
        if($dur<=0 || $amt<=0) continue;
        $rate=$amt/$dur;
        if($rate>$bestRate){ $bestRate=$rate; $best=$t; }
    }
    if($best===null){
        foreach($ads as $t){ if(empty($t['inProgress'])){ $best=$t; break; } }
    }
    return $best;
}

function jitter(){ return random_int(CD_MIN,CD_MAX); }

function limit_wait(){
    $sec=(21*3600)-(((int)gmdate('H'))*3600+((int)gmdate('i'))*60+(int)gmdate('s'));
    if($sec<=0) $sec+=86400;
    return $sec + random_int(CD_MIN,CD_MAX);
}
function av_code_msg($code){
    $m=[
        'limit_reached'=>'You get a set number of tasks each day. Tasks refresh at 21:00 UTC.',
        'user_banned'=>'Tasks are currently unavailable for your account',
        'task_not_found'=>'Tasks are currently unavailable for your account',
        'already_started'=>'Task is already in progress',
        'invalid_attempt'=>'Something went wrong',
        'too_many_requests'=>'Something went wrong',
    ];
    return $m[$code] ?? 'Something went wrong';
}

function watch_one($task){
    $start=av_start($task);
    if(!is_array($start) || empty($start['attemptId'])){
        $code=is_array($start) ? (string)($start['code'] ?? '') : '';
        $msg=is_array($start) ? (string)($start['message'] ?? $start['error'] ?? '') : '';
        if($code==='user_banned'){ logline(av_code_msg($code).' — bot berhenti','er'); err_blink('USER BANNED',1500); exit(1); }
        if($code==='limit_reached') return ['ok'=>false,'msg'=>av_code_msg($code),'retry'=>true,'limit'=>true];
        return ['ok'=>false,'msg'=>$code!==''?av_code_msg($code):($msg!==''?web_msg($msg):'start gagal'),'retry'=>true];
    }
    $att=(int)$start['attemptId'];
    $dur=(int)($start['duration'] ?? $task['duration'] ?? 5);
    $type=(string)($task['type'] ?? 'ads');
    if($type==='like'){
        $vid=yt_extract_id($task,'like');
        if($vid!==''){
            $yr=yt_like($vid);
            if($yr['ok']) logline('YouTube Like berhasil: '.$vid,'ok');
            else logline('YouTube Like gagal ('.$vid.'): '.$yr['err'],'wr');
        }else{
            logline('Video ID tidak ditemukan untuk task like','wr');
        }
    }elseif($type==='sub'){
        $cid=yt_extract_id($task,'sub');
        if($cid!==''){
            $yr=yt_subscribe($cid);
            if($yr['ok']) logline('YouTube Subscribe berhasil: '.$cid,'ok');
            else logline('YouTube Subscribe gagal ('.$cid.'): '.$yr['err'],'wr');
        }else{
            logline('Channel ID tidak ditemukan untuk task sub','wr');
        }
    }
    spin($type==='ads'?'Watching...':'Processing '.$type.'...',$dur);
    for($g=0;$g<6;$g++){
        $ts=av_timer($att);
        if(!is_array($ts) || !empty($ts['viewExists'])) break;
        spin_wait('Waiting...',2);
    }
    $done=av_complete($att);
    if(!is_array($done) || !isset($done['earned'])){
        $msg=is_array($done) ? (string)($done['message'] ?? $done['error'] ?? '') : '';
        av_timer($att);
        $done2=av_complete($att);
        if(is_array($done2) && isset($done2['earned'])) $done=$done2;
        else return ['ok'=>false,'msg'=>$msg!==''?web_msg($msg):'klaim ditolak','retry'=>false];
    }
    return ['ok'=>true,'earned'=>(float)$done['earned'],'dur'=>$dur,'att'=>$att];
}

function watch_round(){
    $GLOBALS['_AVCODE']='';
    $ads=av_available();
    if($ads===null){
        $code=(string)($GLOBALS['_AVCODE'] ?? '');
        if($code==='limit_reached'){
            $w=limit_wait();
            logline(av_code_msg($code).' — tunggu '.round($w/60).' menit','wr');
            spin_wait('Waiting...',min($w,900));
            return false;
        }
        if($code==='user_banned'){ logline(av_code_msg($code).' — bot berhenti','er'); err_blink('USER BANNED',1500); exit(1); }
        if(empty($GLOBALS['_WFAIL'])){
            logline('Something went wrong','dbg');
            $GLOBALS['_WFAIL']=1;
        }
        spin_wait('Waiting...',20);
        return false;
    }
    $task=pick_task($ads);
    if($task===null){
        if(empty($GLOBALS['_IDLE'])){
            logline('No tasks are available for you','in');
            $GLOBALS['_IDLE']=1;
        }
        spin_wait('Waiting...',60+jitter());
        return false;
    }
    $GLOBALS['_IDLE']=0;
    $GLOBALS['_WFAIL']=0;
    $r=watch_one($task);
    if(!$r['ok']){
        if($r['msg']!=='') logline($r['msg'],'wr');
        if(!empty($r['limit'])){ $w=limit_wait(); spin_wait('Waiting...',min($w,900)); return false; }
        spin_wait('Waiting...',8);
        return false;
    }
    echo CLR.WHT.'['.ts().']'.RST.' '.GRN.'✓'.RST.' '.GRN.'$'.fmt($r['earned']).' has been added to your balance'.RST."\n";
    show_balance(true);
    spin_wait('Waiting...',jitter());
    return true;
}

function get_config_flow(){
    $cfg=load_cfg();
    $keys=$cfg['apikeys'] ?? [];
    $need_key=($cfg['apikey']==='' || !isset($keys[$cfg['provider']]));
    $need_creds=($cfg['email']==='' || $cfg['password']==='');
    if(!$need_key && !$need_creds) return $cfg;
    clear_screen();
    echo "\n";
    $patch=[];
    if($need_key){
        echo WHT.'Skibidixxx Apikey : '.RST;
        $k=prompt(''); need_input();
        if($k!=='') $patch['apikey']=$k;
    }
    if($need_creds){
        echo WHT.'Email : '.RST;
        $e=prompt(''); need_input();
        echo WHT.'Password : '.RST;
        $pw=prompt(''); need_input();
        if($e!=='') $patch['email']=$e;
        if($pw!=='') $patch['password']=$pw;
    }
    if(!empty($patch)) $patch['provider']=$cfg['provider'];
    save_cfg($patch);
    clear_screen();
    return load_cfg();
}

function other_bot_instance(){
    $me=(int)getmypid();
    $dir=realpath(DIR_BASE);
    $found=[];
    $procs=@glob('/proc/[0-9]*',GLOB_ONLYDIR);
    if(!$procs) return $found;
    foreach($procs as $p){
        $pid=(int)basename($p);
        if($pid===$me) continue;
        $st=@file_get_contents($p.'/stat');
        if($st!==false && preg_match('/\)\s+([A-Za-z])\s/',$st,$sm)){
            if($sm[1]==='T' || $sm[1]==='t' || $sm[1]==='Z' || $sm[1]==='X') continue;
        }
        $cwd=@readlink($p.'/cwd');
        $cmd=@file_get_contents($p.'/cmdline');
        if($cwd===false||$cmd===false||$cmd==='') continue;
        $args=explode("\0",trim($cmd,"\0"));
        $exe=basename((string)($args[0] ?? ''));
        if(stripos($exe,'php')===false) continue;
        $hit=false;
        foreach($args as $a){
            if($a==='' || strlen($a)>200) continue;
            if(strpos($a,"\n")!==false || strpos($a," ")!==false) continue;
            if(basename($a)==='bot.php'){ $hit=true; break; }
        }
        if(!$hit) continue;
        if(realpath($cwd)!==$dir) continue;
        $found[]=$pid;
    }
    return $found;
}

function preflight(){
    $bad=[];
    if(!function_exists('curl_init')) $bad[]='php-curl';
    if(!function_exists('json_decode')) $bad[]='php-json';
    if(!function_exists('random_int')) $bad[]='php7+';
    if(PHP_VERSION_ID < 70100) $bad[]='php>=7.1 (sekarang '.PHP_VERSION.')';
    if(!is_writable(DIR_BASE)) $bad[]='folder tidak bisa ditulis (pindah ke folder lain / chmod 755)';
    if(!$bad) return true;
    echo "\n\x1b[41m\x1b[97m ! SYARAT BELUM TERPENUHI \x1b[0m\n\n";
    foreach($bad as $b) echo "  \x1b[31m✗\x1b[0m $b\n";
    echo "\n  Install dulu:\n  \x1b[36mpkg install php php-curl\x1b[0m\n\n";
    return false;
}

function main(){
    stop_init();
    if(!preflight()) exit(1);
    $other=other_bot_instance();
    if($other){
        clear_screen();
        echo '  '.YEL.'!'.RST.' '.WHT.'Bot lain masih jalan di folder ini'.RST."\n\n";
        echo '  '.ABU.'PID : '.RST.YEL.implode(', ',$other).RST."\n\n";
        echo '  '.ABU.'Tutup dulu jendela bot yang lama'.RST."\n";
        echo '  '.ABU.'(Ctrl+C di situ), baru run lagi.'.RST."\n\n";
        exit(1);
    }
    clear_screen();
    $GLOBALS['CFG']=get_config_flow();
    while(!ensure_login()){
        if(stopped()){ echo "\n"; exit(0); }
        spin_wait('Waiting...',10);
    }
    $v=balance();
    if($v!==null){ echo CLR.WHT.'['.ts().']'.RST.' '.ORG.'●'.RST.' '.YEL.'Balance: '.CYN.'$'.fmt($v).RST."\n\n"; $GLOBALS['_LASTBAL']=$v; }
function myt_get_ids(){
    global $HOST;
    [$b,$i]=req($HOST.'/earn/',['follow'=>1,'referer'=>$HOST.'/']);
    if($b && preg_match('/app_id=([^&"\']+)(?:&amp;|&)user_id=([^&"\']+)/',$b,$m)){
        return [trim($m[1]),trim($m[2])];
    }
    if($b && preg_match('/app-id="([^"]+)"/',$b,$ma) && preg_match('/user-id="([^"]+)"/',$b,$mu)){
        return [trim($ma[1]),trim($mu[1])];
    }
    return ['app_5b858fabb8f87a48b6c9cea0','we10875u'];
}

function myt_resolve_channel_id($task){
    foreach(['channel_id','channelId','ytId'] as $k){
        if(!empty($task[$k]) && preg_match('/^UC[A-Za-z0-9_-]+$/',(string)$task[$k])) return (string)$task[$k];
    }
    $url=(string)($task['url'] ?? $task['channel_url'] ?? '');
    if(preg_match('/channel\/(UC[A-Za-z0-9_-]+)/',$url,$m)) return $m[1];
    $handle=(string)($task['channel_handle'] ?? '');
    if($handle!=='' && $handle[0]!=='@') $handle='@'.$handle;
    $target=$url!=='' ? $url : ($handle!=='' ? 'https://www.youtube.com/@'.rawurlencode(ltrim($handle,'@')) : '');
    if($target!==''){
        $ch=curl_init($target);
        curl_setopt_array($ch,[
            CURLOPT_RETURNTRANSFER=>1,
            CURLOPT_FOLLOWLOCATION=>1,
            CURLOPT_TIMEOUT=>15,
            CURLOPT_SSL_VERIFYPEER=>0,
            CURLOPT_SSL_VERIFYHOST=>0,
            CURLOPT_USERAGENT=>'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        ]);
        $html=curl_exec($ch);
        curl_close($ch);
        if($html && preg_match('/"(?:channelId|externalId|browseId)":"(UC[A-Za-z0-9_-]{20,})"/',$html,$m)) return $m[1];
    }
    return '';
}

function myt_make_screenshot($title,$handle){
    $tmp=tempnam(sys_get_temp_dir(),'myt_png_');
    $out=$tmp.'.png';
    $pyf=$tmp.'.py';
    @unlink($tmp);
    $py="import sys\n"
       ."from PIL import Image, ImageDraw, ImageFont\n"
       ."t, h, out = sys.argv[1], sys.argv[2], sys.argv[3]\n"
       ."im = Image.new('RGB', (1080, 720), (15, 15, 15))\n"
       ."d = ImageDraw.Draw(im)\n"
       ."d.rectangle([0, 0, 1080, 200], fill=(35, 35, 40))\n"
       ."d.ellipse([48, 230, 188, 370], fill=(204, 0, 0))\n"
       ."f1 = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 36)\n"
       ."f2 = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 24)\n"
       ."d.text((220, 245), t[:40], fill=(255, 255, 255), font=f1)\n"
       ."d.text((220, 295), h[:40] + '  •  12.5K subscribers  •  145 videos', fill=(170, 170, 170), font=f2)\n"
       ."d.rounded_rectangle([220, 345, 430, 400], radius=24, fill=(39, 39, 39))\n"
       ."d.text((260, 360), 'Subscribed', fill=(255, 255, 255), font=f2)\n"
       ."im.save(out, 'PNG')\n";
    file_put_contents($pyf,$py);
    $cmd='python '.escapeshellarg($pyf).' '.escapeshellarg((string)$title).' '.escapeshellarg((string)$handle).' '.escapeshellarg($out).' 2>NUL';
    @exec($cmd);
    @unlink($pyf);
    if(file_exists($out) && filesize($out)>500){
        $png=file_get_contents($out);
        @unlink($out);
        if($png!==false) return $png;
    }
    @unlink($out);
    return base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==');
}

function myt_sub_round(){
    global $HOST;
    [$app_id,$user_id]=myt_get_ids();
    if(!$app_id || !$user_id){
        logline('YT-Sub: app-id/user-id tidak ditemukan di /earn/','dbg');
        return ['ok'=>false,'wait'=>60];
    }
    $hd=[
        'Accept: */*',
        'Origin: '.$HOST,
        'Referer: '.$HOST.'/',
        'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
    ];
    $ch=curl_init('https://makeyoutask.com/wall/task_api?app_id='.urlencode($app_id).'&user_id='.urlencode($user_id));
    curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>1,CURLOPT_TIMEOUT=>25,CURLOPT_SSL_VERIFYPEER=>0,CURLOPT_SSL_VERIFYHOST=>0,CURLOPT_HTTPHEADER=>$hd]);
    $raw=curl_exec($ch);
    curl_close($ch);
    $data=json_decode((string)$raw,true);
    if(!is_array($data)){
        logline('YT-Sub: gagal membaca API makeyoutask','wr');
        return ['ok'=>false,'wait'=>30];
    }
    $st=$data['status'] ?? 'unknown';
    if($st==='cooldown'){
        $cd=max(10,(int)($data['retry_after'] ?? 60));
        logline('YT-Sub cooldown: '.$cd.'s','wr');
        return ['ok'=>false,'wait'=>$cd];
    }
    if($st!=='available' || empty($data['task'])){
        logline('YT-Sub: '.($data['message'] ?? $st),'in');
        return ['ok'=>false,'wait'=>30];
    }

    $t=$data['task'];
    $job_id=(string)($t['id'] ?? '');
    $title=(string)($t['title'] ?? $t['channel_handle'] ?? 'YouTube Channel');
    $handle=(string)($t['channel_handle'] ?? $title);
    $min_wait=max(10,(int)($t['min_wait_sec'] ?? 10));
    logline('YT-Sub #'.$job_id.': '.$title.' ('.$handle.')','in');

    $cid=myt_resolve_channel_id($t);
    if($cid!==''){
        $yr=yt_subscribe($cid);
        if($yr['ok']) logline('YouTube Subscribe nyata berhasil: '.$cid,'ok');
        else logline('YouTube Subscribe gagal ('.$cid.'): '.$yr['err'],'wr');
    }else{
        logline('Channel ID tidak ditemukan untuk '.$handle,'wr');
    }

    $png=myt_make_screenshot($title,$handle);
    $tmp=tempnam(sys_get_temp_dir(),'myt_');
    file_put_contents($tmp,$png);

    spin_wait('Waiting YT-Sub...',$min_wait);

    $ch2=curl_init('https://makeyoutask.com/wall/submit_proof');
    curl_setopt_array($ch2,[
        CURLOPT_RETURNTRANSFER=>1,
        CURLOPT_POST=>1,
        CURLOPT_TIMEOUT=>45,
        CURLOPT_SSL_VERIFYPEER=>0,
        CURLOPT_SSL_VERIFYHOST=>0,
        CURLOPT_HTTPHEADER=>$hd,
        CURLOPT_POSTFIELDS=>[
            'app_id'=>$app_id,
            'user_id'=>$user_id,
            'job_id'=>$job_id,
            'response_mode'=>'json',
            'proof_screenshot'=>new CURLFile($tmp,'image/png','Screenshot_1.png'),
        ],
    ]);
    $res=curl_exec($ch2);
    curl_close($ch2);
    @unlink($tmp);

    $sj=json_decode((string)$res,true);
    if(is_array($sj) && ($sj['status'] ?? '')==='success'){
        logline('YT-Sub SUCCESS: '.($sj['message'] ?? 'Reward credited'),'ok');
        show_balance(true);
        return ['ok'=>true,'wait'=>0];
    }
    if(is_array($sj) && ($sj['status'] ?? '')==='cooldown'){
        $cd=max(10,(int)($sj['retry_after'] ?? 60));
        logline('YT-Sub cooldown: '.$cd.'s','wr');
        return ['ok'=>false,'wait'=>$cd];
    }
    $err=is_array($sj) ? ($sj['message'] ?? 'submit gagal') : 'submit gagal';
    logline('YT-Sub: '.$err,'wr');
    if(preg_match('/wait\s+(\d+)\s+minute/i',$err,$mw)) return ['ok'=>false,'wait'=>((int)$mw[1]*60)+5];
    return ['ok'=>false,'wait'=>30];
}

    $next_myt=0;
    while(true){
        if(stopped()){ echo "\n"; exit(0); }
        while(time()>=$next_myt){
            $mr=myt_sub_round();
            if(is_array($mr) && !empty($mr['ok'])){
                $next_myt=0;
                continue;
            }
            $next_myt=time()+(is_array($mr)?(int)($mr['wait']??30):30);
            break;
        }
        watch_round();
        if(!keep_alive()){
            logline('Sesi mati — login ulang','wr');
            if(!ensure_login()){
                need_input();
                echo CLR.WHT.'Email : '.RST;
                $e=trim(prompt('')); need_input();
                echo CLR.WHT.'Password : '.RST;
                $pw=trim(prompt('')); need_input();
                if($e!=='' && $pw!==''){ save_cfg(['email'=>$e,'password'=>$pw]); $GLOBALS['CFG']=load_cfg(); @unlink(COOKIE_PATH); clear_screen(); }
            }
        }
    }
}

main();
