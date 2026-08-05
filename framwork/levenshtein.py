#this function calculates the levenshtein distance between two strings 
# and levenshtein distance is the minimum number of single-character edits 
# (insertions, deletions, or substitutions) required to change one string into
#  the other.
def levenshtein(str_a,str_b):
    len_a=len(str_a)
    len_b=len(str_b)
    grid=[[0 for j in range(len_b+1)] for i in range(len_a+1)]
    for i in range(len_a+1):
        grid[i][0]=i
    for j in range(len_b+1):
        grid[0][j]=j
    for i in range(1,len_a+1):
        for j in range(1,len_b+1):
            char_a=str_a[i-1]
            char_b=str_b[j-1]
            if char_a==char_b:
                grid[i][j]=grid[i-1][j-1]
            else:
                above=grid[i-1][j]
                left=grid[i][j-1]
                diagnol=grid[i-1][j-1]
                grid[i][j]=min(above,left,diagnol)+1
    return grid[len_a][len_b]
