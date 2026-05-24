#!/usr/bin/env perl
use strict;
use warnings;
use JSON;
use HTTP::Tiny;
use Time::HiRes qw(time);
use MIME::Base64;

my $API_KEY = $ENV{YI_API_KEY} || die "未设置 YI_API_KEY\n";
my $API_BASE = $ENV{YI_API_BASE} || "https://api.apiyi.com/v1";

my ($ref_image, $prompt_file, $size, $output) = @ARGV;
die "用法: perl generate_with_ref.pl <参考图> <提示词文件> <size> <输出文件>\n"
    unless $ref_image && $prompt_file && $size && $output;

# 读取参考图并转 base64
open(my $img_fh, "<:raw", $ref_image) or die "无法读取 $ref_image: $!\n";
my $img_data = do { local $/; <$img_fh> };
close $img_fh;
my $img_b64 = encode_base64($img_data);
$img_b64 =~ s/\s//g;
my $img_size_kb = length($img_data) / 1024;
printf "  [参考图] %s (%.1f KB)\n", $ref_image, $img_size_kb;

# 读取提示词
open(my $fh, "<:encoding(UTF-8)", $prompt_file) or die "无法读取 $prompt_file: $!\n";
my $prompt = do { local $/; <$fh> };
close $fh;
$prompt =~ s/\s+$//;

# 构建 chat messages
my $messages = [
    {
        role => "user",
        content => [
            {
                type => "image_url",
                image_url => {
                    url => "data:image/png;base64," . $img_b64,
                    detail => "high",
                }
            },
            {
                type => "text",
                text => $prompt,
            }
        ]
    }
];

my $payload = encode_json({
    model => "gpt-image-2-vip",
    messages => $messages,
    size => $size,
});

print "  [提示词长度] " . length($prompt) . " 字符\n";
print "  [等待] 正在基于参考图生成（预计 90-150 秒，超时 300s）...\n";

my $start = time();

my $http = HTTP::Tiny->new(timeout => 300);
my $resp = $http->post(
    "$API_BASE/chat/completions",
    {
        headers => {
            "Content-Type" => "application/json",
            "Authorization" => "Bearer $API_KEY",
        },
        content => $payload,
    }
);

my $elapsed = time() - $start;
printf "  [耗时] %.1fs\n", $elapsed;

if (!$resp->{success}) {
    my $body = substr($resp->{content} // "", 0, 800);
    die "  [失败] HTTP $resp->{status}: $body\n";
}

print "  [状态] HTTP $resp->{status}\n";

my $data = decode_json($resp->{content});

# 尝试多种响应格式
my $url;

# 格式1: images/generations 风格 { data: [{ url: ... }] }
if ($data->{data} && $data->{data}[0]{url}) {
    $url = $data->{data}[0]{url};
}
# 格式2: chat/completions 风格，图片在 message content 中
elsif ($data->{choices} && $data->{choices}[0]{message}{content}) {
    my $content = $data->{choices}[0]{message}{content};
    if ($content =~ /(https?:\/\/\S+\.(?:png|jpg|jpeg|webp))/i) {
        $url = $1;
    } elsif ($content =~ /!\[.*?\]\((https?:\/\/\S+)\)/i) {
        $url = $1;
    } else {
        print "  [响应内容] " . substr($content, 0, 500) . "\n";
        die "  [失败] 无法从响应中提取图片 URL\n";
    }
}
# 格式3: 可能直接在顶层有 url
elsif ($data->{url}) {
    $url = $data->{url};
}
else {
    print "  [原始响应] " . substr($resp->{content}, 0, 800) . "\n";
    die "  [失败] 未知的响应格式\n";
}

print "  [URL] $url\n";
print "  [提示] 正在下载图片...\n";

my $img_resp = $http->get($url);
if (!$img_resp->{success}) {
    die "  [下载失败] HTTP $img_resp->{status}\n";
}

open(my $out, ">:raw", $output) or die "无法写入 $output: $!\n";
print $out $img_resp->{content};
close $out;

my $size_kb = length($img_resp->{content}) / 1024;
printf "  [保存] %s (%.1f KB)\n", $output, $size_kb;
print "\n✓ 完成: $output\n";
