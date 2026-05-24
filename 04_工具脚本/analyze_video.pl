#!/usr/bin/env perl
use strict;
use warnings;
use JSON;
use HTTP::Tiny;
use MIME::Base64;
use Time::HiRes qw(time);

my $API_KEY = $ENV{YI_API_KEY} || die "未设置 YI_API_KEY\n";
my $API_BASE = $ENV{YI_API_BASE} || "https://api.apiyi.com/v1";

my ($video_path, $question) = @ARGV;
die "用法: perl analyze_video.pl <视频文件> <问题>\n" unless $video_path && $question;

open(my $fh, "<:raw", $video_path) or die "无法读取 $video_path: $!\n";
my $video_data = do { local $/; <$fh> };
close $fh;
my $video_b64 = encode_base64($video_data);
$video_b64 =~ s/\s//g;
my $video_url = "data:video/mp4;base64," . $video_b64;
printf "  [视频] %s (%.1f MB)\n", $video_path, length($video_data) / 1024 / 1024;
print "  [问题] $question\n";
print "  [等待] 正在分析视频...\n";

my $start = time();

my $http = HTTP::Tiny->new(timeout => 180);
my $resp = $http->post(
    "$API_BASE/chat/completions",
    {
        headers => {
            "Content-Type" => "application/json",
            "Authorization" => "Bearer $API_KEY",
        },
        content => encode_json({
            model => "gemini-2.5-flash",
            messages => [
                { role => "system", content => "你是一个专业的电影美术指导和视觉特效分析师。请用中文回答，分析要具体、专业、有建设性。" },
                {
                    role => "user",
                    content => [
                        { type => "text", text => $question },
                        { type => "image_url", image_url => { url => $video_url }, mime_type => "video/mp4" }
                    ]
                }
            ],
            temperature => 0.3,
            max_tokens => 4096
        }),
    }
);

my $elapsed = time() - $start;
printf "  [耗时] %.1fs\n", $elapsed;

if (!$resp->{success}) {
    my $body = substr($resp->{content} // "", 0, 500);
    die "  [失败] HTTP $resp->{status}: $body\n";
}

my $result = decode_json($resp->{content});
my $answer = $result->{choices}[0]{message}{content};
print "\n" . "=" x 60 . "\n";
print $answer;
print "\n" . "=" x 60 . "\n";
