namespace Rasid.Infrastructure.Pii;

/// <summary>
/// Rejects regex constructs outside the subset shared by Python "re" and .NET NonBacktracking (D14, Spec 12.1).
/// Returns a category name only: never the regex text.
/// </summary>
internal static class PiiRegexDialect
{
    public static string? FindViolation(string regex)
    {
        var inClass = false;
        var classFirst = false;
        var lastWasQuantifier = false;

        for (var i = 0; i < regex.Length; i++)
        {
            var c = regex[i];

            if (c == '\\')
            {
                if (i + 1 >= regex.Length)
                {
                    return "dangling_escape";
                }

                var violation = EscapeViolation(regex[++i]);
                if (violation is not null)
                {
                    return violation;
                }

                classFirst = false;
                lastWasQuantifier = false;
                continue;
            }

            if (c == '$')
            {
                return "end_anchor";
            }

            if (inClass)
            {
                if (c == ']' && !classFirst)
                {
                    inClass = false;
                    lastWasQuantifier = false;
                }

                classFirst = false;
                continue;
            }

            switch (c)
            {
                case '[':
                    inClass = true;
                    classFirst = true;
                    if (i + 1 < regex.Length && regex[i + 1] == '^')
                    {
                        i++;
                    }

                    lastWasQuantifier = false;
                    break;

                case '(':
                    if (i + 1 < regex.Length && regex[i + 1] == '?')
                    {
                        var kind = i + 2 < regex.Length ? regex[i + 2] : '\0';
                        switch (kind)
                        {
                            case ':':
                                i += 2;
                                break;
                            case '=':
                            case '!':
                                return "lookaround";
                            case '<':
                                return i + 3 < regex.Length && (regex[i + 3] == '=' || regex[i + 3] == '!')
                                    ? "lookaround"
                                    : "named_group";
                            case 'P':
                            case '\'':
                                return "named_group";
                            case '>':
                                return "atomic_group";
                            case '(':
                                return "conditional";
                            case '#':
                                return "comment_group";
                            case 'i':
                                if (i == 0 && string.CompareOrdinal(regex, i, "(?i)", 0, 4) == 0)
                                {
                                    i += 3;
                                    break;
                                }

                                return "inline_flag";
                            default:
                                return "inline_flag";
                        }
                    }

                    lastWasQuantifier = false;
                    break;

                case '*':
                    lastWasQuantifier = true;
                    break;

                case '?':
                    // "?" right after a quantifier is the lazy marker.
                    lastWasQuantifier = !lastWasQuantifier;
                    break;

                case '+':
                    if (lastWasQuantifier)
                    {
                        return "possessive_quantifier";
                    }

                    lastWasQuantifier = true;
                    break;

                case '}':
                    lastWasQuantifier = true;
                    break;

                default:
                    lastWasQuantifier = false;
                    break;
            }
        }

        return null;
    }

    private static string? EscapeViolation(char next) => next switch
    {
        >= '1' and <= '9' => "backreference",
        'k' => "backreference",
        'p' or 'P' => "unicode_property",
        'Z' => "end_anchor",
        'b' or 'B' => "word_boundary",
        'd' or 's' or 'w' or 'D' or 'S' or 'W' => "shorthand_class",
        _ => null,
    };
}