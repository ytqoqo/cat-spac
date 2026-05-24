#!/usr/bin/env perl
use strict;
use warnings;
use JSON;
use HTTP::Tiny;
use Time::HiRes qw(time);

my $API_KEY = $ENV{YI_API_KEY} || die "未设置 YI_API_KEY\n";
my $API_BASE = $ENV{YI_API_BASE} || "https://api.apiyi.com/v1";

my ($prompt_file, $size, $output, $model, $quality) = @ARGV;
$model ||= "gpt-image-2-vip";
die "用法: perl generate.pl <提示词文件> <size> <输出文件> [模型] [quality]\n"
    unless $prompt_file && $size && $output;

open(my $fh, "<:encoding(UTF-8)", $prompt_file) or die "无法读取 $prompt_file: $!\n";
my $prompt = do { local $/; <$fh> };
close $fh;
$prompt =~ s/\s+$//;

my $payload_data = {
    model => $model,
    prompt => $prompt,
    size => $size,
    response_format => "url",
};
$payload_data->{quality} = $quality if $quality;
my $payload = encode_json($payload_data);

print "  [请求] model=$model, size=$size";
print ", quality=$quality" if $quality;
print "\n";
print "  [提示词长度] " . length($prompt) . " 字符\n";
print "  [等待] 正在生成图片（预计 90-150 秒，超时 300s）...\n";

my $start = time();

my $http = HTTP::Tiny->new(timeout => 300);
my $resp = $http->post(
    "$API_BASE/images/generations",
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
    my $body = substr($resp->{content} // "", 0, 500);
    die "  [失败] HTTP $resp->{status}: $body\n";
}

print "  [状态] HTTP $resp->{status}\n";

my $data = decode_json($resp->{content});
my $url = $data->{data}[0]{url} or die "  [失败] 响应中无 URL\n";

print "  [URL] $url\n";
print "  [提示] URL 有效期约24小时，正在下载...\n";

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
