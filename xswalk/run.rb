#!/usr/bin/env ruby
# Ruby runner for xs-walk cases. Usage: ruby run.rb <cases.jsonl> <out.jsonl>
require 'json'
require 'base64'

def dec_str(a)
  if a.is_a?(String)
    a.dup.force_encoding('UTF-8')
  elsif a.is_a?(Hash) && a['b64']
    Base64.decode64(a['b64']).force_encoding('UTF-8')
  elsif a.is_a?(Hash) && a['rune']
    [a['rune']].pack('U')
  else
    ''
  end
end

def enc_str(s)
  { 'b64' => Base64.strict_encode64(s.to_b) }
end

def enc_strs(ss)
  ss.map { |s| enc_str(s) }
end

def run(c)
  fn = c['fn']
  a = c['args']
  case fn
  when 'LeftJustify'  then { 'result' => enc_str(dec_str(a[0]).ljust(a[1], dec_str(a[2]))) }
  when 'RightJustify' then { 'result' => enc_str(dec_str(a[0]).rjust(a[1], dec_str(a[2]))) }
  when 'Center'       then { 'result' => enc_str(dec_str(a[0]).center(a[1], dec_str(a[2]))) }
  when 'Partition'    then { 'result' => enc_strs(dec_str(a[0]).partition(dec_str(a[1]))) }
  when 'LastPartition' then { 'result' => enc_strs(dec_str(a[0]).rpartition(dec_str(a[1]))) }
  when 'Translate'    then { 'result' => enc_str(dec_str(a[0]).tr(dec_str(a[1]), dec_str(a[2]))) }
  when 'Delete'       then { 'result' => enc_str(dec_str(a[0]).delete(dec_str(a[1]))) }
  when 'Count'        then { 'result' => dec_str(a[0]).count(dec_str(a[1])) }
  when 'Squeeze'
    s = dec_str(a[0])
    p = dec_str(a[1])
    # xstrings documents: empty pattern squeezes all runes; ruby no-arg squeeze does that
    { 'result' => enc_str(p.empty? ? s.squeeze : s.squeeze(p)) }
  when 'Insert'       then { 'result' => enc_str(dec_str(a[0]).insert(a[2], dec_str(a[1]))) }
  when 'Reverse'      then { 'result' => enc_str(dec_str(a[0]).reverse) }
  when 'SwapCase'     then { 'result' => enc_str(dec_str(a[0]).swapcase) }
  when 'Successor'    then { 'result' => enc_str(dec_str(a[0]).succ) }
  when 'Scrub'        then { 'result' => enc_str(dec_str(a[0]).scrub(dec_str(a[1]))) }
  when 'Len'          then { 'result' => dec_str(a[0]).length }
  else { 'skip' => "no ruby mapping for #{fn}" }
  end
rescue => e
  { 'error' => "#{e.class}: #{e.message}" }
end

cases = File.readlines(ARGV[0]).reject { |l| l.strip.empty? }.map { |l| JSON.parse(l) }
File.open(ARGV[1], 'w') do |out|
  cases.each do |c|
    r = run(c)
    r['id'] = c['id']
    out.puts JSON.generate(r)
  end
end
warn "ruby runner done: #{cases.length} cases, ruby #{RUBY_VERSION}"
