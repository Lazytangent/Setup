-- Show the Vietnamese syllable inline instead of the Telex keys
-- (tiếng, not tieengs), as Bamboo does.
return function(input, env)
  for cand in input:iter() do
    cand.preedit = cand.text
    yield(cand)
  end
end
